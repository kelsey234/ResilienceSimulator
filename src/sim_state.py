from collections import deque


class SimState:
    """Central simulation state for the mission operations view."""

    def __init__(self) -> None:
        self.sim_time = 0.0
        self.orbit_number = 1
        self.mission_phase = "SUNLIT PAYLOAD OPS"
        self.phase_summary = "Primary payload operations in progress."
        self.phase_time_remaining = 0.0

        self.mode = "NOMINAL"
        self.security_posture = "MONITORED"
        self.in_sun = True
        self.ground_contact = True
        self.paused = False

        self.true_battery_pct = 82.0
        self.reported_battery_pct = 82.0
        self.bus_voltage = 28.4
        self.temperature = 18.5
        self.signal_db = 91.0
        self.attitude_error = 0.14
        self.data_rate_kbps = 2048
        self.payload_state = "STANDBY"

        self.active_scenario = "Nominal operations"
        self.scenario_summary = "All spacecraft subsystems are reporting within expected limits."
        self.mission_impact = "No active mission degradation."
        self.recommended_action = "Continue routine monitoring and compare primary and backup telemetry."
        self.outcome_summary = "No incident outcome recorded."
        self.incident_stage = "NOMINAL"
        self.incident_stage_summary = "No active anomaly under investigation."
        self.pending_event_key = None
        self.pending_event_name = "NONE"
        self.indicator_timer = 0.0
        self.response_deadline = 0.0
        self.selected_response = "Awaiting operator action."
        self.last_response_result = "No response required."
        self.autonomous_mitigation_enabled = True
        self.autonomous_action_timer = 0.0
        self.autonomous_action_status = "Autonomous mitigation standing by."
        self.last_resolution_source = "NONE"

        self.spoof_timer = 0.0
        self.jam_timer = 0.0
        self.attitude_timer = 0.0
        self.safe_mode_timer = 0.0
        self.payload_timer = 0.0

        self.next_event_time = 120.0
        self.last_event_source = "Autonomous threat engine idle."
        self.event_cooldown = 0.0
        self.threat_model = "ACTIVE"
        self.expected_activity = "LOW"
        self.recent_indicators = deque(
            [
                "No confirmed hostile activity in current orbital segment.",
                "Telemetry trust baseline established from nominal pass history.",
            ],
            maxlen=6,
        )

        self.resilience_score = 100
        self.mission_continuity = 100
        self.detected_incidents = 0
        self.resolved_incidents = 0
        self.total_incidents = 0
        self.manual_successes = 0
        self.autonomous_successes = 0
        self.autonomous_interventions = 0

        self.last_attack = "NONE"
        self.attack_log = deque(maxlen=8)
        self.alert_log = deque(
            [
                "Mission initialized. Flight software heartbeat stable.",
                "Telemetry pipeline synchronized with ground segment.",
            ],
            maxlen=12,
        )
        self.response_log = deque(["No operator responses logged."], maxlen=10)
        self.packets = deque(maxlen=240)

    @property
    def eclipse_fraction(self) -> float:
        return 1.0 if not self.in_sun else 0.0

    def reset_scenario_brief(self) -> None:
        self.active_scenario = "Nominal operations"
        self.scenario_summary = "All spacecraft subsystems are reporting within expected limits."
        self.mission_impact = "No active mission degradation."
        self.recommended_action = "Continue routine monitoring and compare primary and backup telemetry."
        self.outcome_summary = "No incident outcome recorded."
        self.incident_stage = "NOMINAL"
        self.incident_stage_summary = "No active anomaly under investigation."
        self.pending_event_key = None
        self.pending_event_name = "NONE"
        self.indicator_timer = 0.0
        self.response_deadline = 0.0
        self.selected_response = "Awaiting operator action."
        self.last_response_result = "No response required."
        self.autonomous_action_timer = 0.0
        self.autonomous_action_status = "Autonomous mitigation standing by."
        self.last_resolution_source = "NONE"
