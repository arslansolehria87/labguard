"""
LabGuard – Alert Engine
========================
Evaluates all system metrics against configurable thresholds and
produces:

* A list of active alerts (warning / critical)
* A composite **Health Score** (0–100) with a human-readable grade

The Health Score is calculated as a weighted average:

    Score = (CPU × 0.20) + (RAM × 0.25) + (Disk × 0.20)
          + (Apache × 0.20) + (Network × 0.15)

Each sub-score is 100 (healthy), 50 (warning), or 10 (critical / down).
"""

from typing import Dict, List, Tuple

from .config_manager import ConfigManager


class AlertEngine:
    """Compare live metrics against thresholds and score overall health."""

    def __init__(self, config: ConfigManager):
        self._config = config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate_all(self, metrics: Dict) -> Dict:
        """
        Run every metric through the threshold engine.

        Parameters
        ----------
        metrics : dict
            Must contain the following top-level keys (each a dict or float):
            ``cpu_usage``, ``ram``, ``disk``, ``apache``, ``network``.

            Detailed shapes:
            - ``cpu_usage``: float (percent)
            - ``ram``: dict with ``percent`` key
            - ``disk``: dict with ``percent`` key
            - ``apache``: dict with ``running`` key (bool)
            - ``network``: dict with ``reachable`` key (bool) and
              optionally ``latency_ms``

        Returns
        -------
        dict
            ``health_score`` (int 0–100),
            ``health_status`` (str: HEALTHY / FAIR / DEGRADED / CRITICAL),
            ``health_color`` (str: hex colour),
            ``alerts`` (list of alert dicts)
        """
        alerts: List[Dict] = []

        # --- CPU ---
        cpu = metrics.get('cpu_usage', 0.0)
        cpu_level = self._check_level(cpu, 'cpu')
        if cpu_level:
            alerts.append({
                'metric': 'CPU',
                'level': cpu_level,
                'value': cpu,
                'message': f'CPU usage at {cpu:.1f}%',
            })

        # --- RAM ---
        ram_pct = metrics.get('ram', {}).get('percent', 0.0)
        ram_level = self._check_level(ram_pct, 'ram')
        if ram_level:
            alerts.append({
                'metric': 'RAM',
                'level': ram_level,
                'value': ram_pct,
                'message': f'RAM usage at {ram_pct:.1f}%',
            })

        # --- Disk ---
        disk_pct = metrics.get('disk', {}).get('percent', 0.0)
        disk_level = self._check_level(disk_pct, 'disk')
        if disk_level:
            alerts.append({
                'metric': 'Disk',
                'level': disk_level,
                'value': disk_pct,
                'message': f'Disk usage at {disk_pct:.1f}%',
            })

        # --- Apache ---
        apache = metrics.get('apache', {})
        apache_running = apache.get('running', True)
        if not apache_running:
            alerts.append({
                'metric': 'Apache',
                'level': 'critical',
                'value': 0,
                'message': f'Apache service is DOWN – {apache.get("status_text", "inactive")}',
            })

        # --- Network ---
        network = metrics.get('network', {})
        net_reachable = network.get('reachable', True)
        net_latency = network.get('latency_ms', 0.0)
        if not net_reachable:
            alerts.append({
                'metric': 'Network',
                'level': 'critical',
                'value': 0,
                'message': 'Lab router is UNREACHABLE',
            })
        elif net_latency > 100:
            alerts.append({
                'metric': 'Network',
                'level': 'warning',
                'value': net_latency,
                'message': f'High router latency: {net_latency:.1f} ms',
            })

        # Health score
        score, status = self.calculate_health_score(metrics)
        color = self._score_color(score)

        return {
            'health_score': score,
            'health_status': status,
            'health_color': color,
            'alerts': alerts,
        }

    def calculate_health_score(self, metrics: Dict) -> Tuple[int, str]:
        """
        Compute a weighted health score (0–100).

        Returns
        -------
        tuple[int, str]
            ``(score, grade)`` where grade ∈ {HEALTHY, FAIR, DEGRADED, CRITICAL}.
        """
        cpu = metrics.get('cpu_usage', 0.0)
        ram_pct = metrics.get('ram', {}).get('percent', 0.0)
        disk_pct = metrics.get('disk', {}).get('percent', 0.0)
        apache_ok = metrics.get('apache', {}).get('running', True)
        net_ok = metrics.get('network', {}).get('reachable', True)

        cpu_score = self._metric_score(cpu, 'cpu')
        ram_score = self._metric_score(ram_pct, 'ram')
        disk_score = self._metric_score(disk_pct, 'disk')
        apache_score = 100 if apache_ok else 0
        net_score = 100 if net_ok else 0

        weighted = (
            cpu_score * 0.20
            + ram_score * 0.25
            + disk_score * 0.20
            + apache_score * 0.20
            + net_score * 0.15
        )
        score = int(round(weighted))

        if score >= 90:
            grade = 'HEALTHY'
        elif score >= 70:
            grade = 'FAIR'
        elif score >= 50:
            grade = 'DEGRADED'
        else:
            grade = 'CRITICAL'

        return score, grade

    # ------------------------------------------------------------------
    # Level classification
    # ------------------------------------------------------------------

    def get_level(self, value: float, metric: str) -> str:
        """
        Return ``'normal'``, ``'warning'``, or ``'critical'`` for a
        given metric value.
        """
        warn = self._config.get_threshold(metric, 'warning')
        crit = self._config.get_threshold(metric, 'critical')
        if value >= crit:
            return 'critical'
        if value >= warn:
            return 'warning'
        return 'normal'

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _check_level(self, value: float, metric: str):
        """Return the alert level string or ``None`` if normal."""
        level = self.get_level(value, metric)
        return level if level != 'normal' else None

    def _metric_score(self, value: float, metric: str) -> float:
        """Map a metric's current level to a sub-score (100/50/10)."""
        level = self.get_level(value, metric)
        if level == 'critical':
            return 10
        if level == 'warning':
            return 50
        return 100

    @staticmethod
    def _score_color(score: int) -> str:
        """Return a hex colour code for the given health score."""
        if score >= 90:
            return '#3fb950'   # green
        if score >= 70:
            return '#d29922'   # orange/yellow
        if score >= 50:
            return '#e36209'   # dark orange
        return '#f85149'       # red
