import math
import random
import time

from nicegui import ui

from sim_state import SimState


EVENT_DEFINITIONS = {
    "battery_spoof": {
        "display_name": "Fake Low Battery Telemetry",
        "console_name": "BATTERY TELEMETRY SPOOF",
        "subsystem": "Power",
        "effect": "Telemetry Integrity",
        "windows": ("Any orbital phase",),
        "indicator_messages": [
            "Power telemetry trust degraded. State-of-charge trend diverges from bus voltage signature.",
            "Low-rate discrepancy observed between battery estimate and thermal/power balance.",
        ],
        "detail": "battery state-of-charge feed diverged from power subsystem truth",
        "summary": "The power system is healthy, but the number shown to the ground station is being falsified.",
        "impact": "Ground operators may think the spacecraft is losing power and command unnecessary power-saving actions.",
        "recommended_action": "Cross-check battery telemetry against bus voltage and thermal trends before changing mission mode.",
        "preferred_responses": {"VERIFY TELEMETRY", "HOLD COMMANDS"},
        "risk_if_missed": "False power depletion drives needless mission curtailment.",
        "duration": 90.0,
        "severity": "WARNING",
    },
    "comms_jam": {
        "display_name": "Jam Ground Communications",
        "console_name": "RF LINK JAMMING",
        "subsystem": "Communications",
        "effect": "Link Denial",
        "windows": ("Ground contact",),
        "indicator_messages": [
            "Downlink margin volatility increasing during contact geometry.",
            "Burst packet loss observed near anticipated acquisition-of-signal window.",
        ],
        "detail": "downlink margin collapsed across the ground contact window",
        "summary": "Radio interference is degrading the link right when the satellite should be talking to the ground station.",
        "impact": "Telemetry delivery becomes unreliable and the team can miss a scheduled contact opportunity.",
        "recommended_action": "Hold critical commanding, wait for a cleaner pass, and confirm loss of link is not a spacecraft fault.",
        "preferred_responses": {"HOLD COMMANDS", "VERIFY TELEMETRY"},
        "risk_if_missed": "Critical commands may be sent blindly during an unstable link.",
        "duration": 75.0,
        "severity": "NEGATIVE",
    },
    "attitude_replay": {
        "display_name": "Replay Old Pointing Command",
        "console_name": "ATTITUDE COMMAND REPLAY",
        "subsystem": "ADCS",
        "effect": "Command Integrity",
        "windows": ("Sunlit payload operations",),
        "indicator_messages": [
            "Attitude-control command cadence mismatched against current timeline.",
            "Pointing residuals increasing ahead of scheduled payload tasking.",
        ],
        "detail": "stale attitude control command bundle reintroduced into the bus",
        "summary": "An old attitude-control command is replayed, causing the spacecraft to point incorrectly.",
        "impact": "Pointing accuracy degrades, payload operations are interrupted, and the spacecraft may enter safe-hold.",
        "recommended_action": "Validate the command timeline, isolate the suspect command source, and recover stable pointing before payload use.",
        "preferred_responses": {"ISOLATE SUBSYSTEM", "HOLD COMMANDS"},
        "risk_if_missed": "Payload collection may be lost and bus stability can degrade into safe-hold.",
        "duration": 60.0,
        "severity": "WARNING",
    },
    "safe_mode_abuse": {
        "display_name": "Unauthorized Safe-Mode Command",
        "console_name": "UNAUTHORIZED SAFE-MODE ENTRY",
        "subsystem": "Bus Control",
        "effect": "Mode Abuse",
        "windows": ("Any orbital phase",),
        "indicator_messages": [
            "Unexpected mode-authority request detected outside nominal procedures.",
            "Command origin and planned mode timeline no longer align.",
        ],
        "detail": "an unapproved command forced the bus into protective operations",
        "summary": "A suspicious command has forced the spacecraft into safe mode even though no real fault required it.",
        "impact": "Payload collection stops and the spacecraft shifts into a defensive posture, reducing mission availability.",
        "recommended_action": "Verify command authority, isolate the source of the mode change, and restore nominal operations only after validation.",
        "preferred_responses": {"ISOLATE SUBSYSTEM", "VERIFY TELEMETRY"},
        "risk_if_missed": "Mission availability is reduced while adversary command influence remains unchallenged.",
        "duration": 70.0,
        "severity": "NEGATIVE",
    },
    "payload_malware": {
        "display_name": "Payload Computer Malware",
        "console_name": "PAYLOAD SOFTWARE COMPROMISE",
        "subsystem": "Payload",
        "effect": "Malware Containment",
        "windows": ("Sunlit payload operations",),
        "indicator_messages": [
            "Payload processor heartbeat jitter exceeds nominal envelope.",
            "Instrument tasking latency elevated during imaging sequence preparation.",
        ],
        "detail": "payload processor behavior indicates software compromise and quarantine",
        "summary": "The mission instrument computer appears compromised, so payload operations are being shut down to contain the problem.",
        "impact": "Mission data collection is interrupted while the payload is isolated from the rest of the spacecraft.",
        "recommended_action": "Suspend payload commanding, quarantine the affected subsystem, and switch to bus-only health monitoring.",
        "preferred_responses": {"ISOLATE SUBSYSTEM", "ENTER SAFE MODE"},
        "risk_if_missed": "Compromised payload software may continue to corrupt data or pivot further into the bus.",
        "duration": 80.0,
        "severity": "WARNING",
    },
}

RESPONSE_OPTIONS = [
    "VERIFY TELEMETRY",
    "HOLD COMMANDS",
    "ISOLATE SUBSYSTEM",
    "ENTER SAFE MODE",
    "CONTINUE OPERATIONS",
]


def add_alert(sim: SimState, message: str) -> None:
    stamped = f"{time.strftime('%H:%M:%S')} | {message}"
    sim.alert_log.appendleft(stamped)


def add_indicator(sim: SimState, message: str) -> None:
    stamped = f"{time.strftime('%H:%M:%S')} | {message}"
    sim.recent_indicators.appendleft(stamped)


def add_response_log(sim: SimState, message: str) -> None:
    if len(sim.response_log) == 1 and sim.response_log[0] == "No operator responses logged.":
        sim.response_log.clear()
    sim.response_log.appendleft(f"{time.strftime('%H:%M:%S')} | {message}")


def update_mission_phase(sim: SimState, orbit_fraction: float) -> None:
    if sim.ground_contact:
        sim.mission_phase = "GROUND CONTACT"
        sim.phase_summary = "Ground segment visibility active. Commanding and telemetry exchange prioritized."
    elif sim.in_sun:
        sim.mission_phase = "SUNLIT PAYLOAD OPS"
        sim.phase_summary = "Primary payload operations in progress."
    else:
        sim.mission_phase = "ECLIPSE HOUSEKEEPING"
        sim.phase_summary = "Spacecraft in eclipse. Power conservation and housekeeping tasks prioritized."

    phase_boundaries = [0.18, 0.34, 0.62, 0.68, 0.82, 1.0]
    next_boundary = next(boundary for boundary in phase_boundaries if orbit_fraction < boundary)
    sim.phase_time_remaining = max(0.0, (next_boundary - orbit_fraction) * 5400)


def schedule_next_event(sim: SimState) -> None:
    sim.next_event_time = sim.sim_time + random.uniform(95.0, 210.0)
    sim.last_event_source = "Threat engine monitoring for anomalous telemetry signatures."
    time_to_next = sim.next_event_time - sim.sim_time
    if time_to_next < 120:
        sim.expected_activity = "ELEVATED"
    elif time_to_next < 180:
        sim.expected_activity = "MODERATE"
    else:
        sim.expected_activity = "LOW"

    if sim.ground_contact:
        add_indicator(sim, "Ground contact window active. Communications threat surface increased.")
    elif sim.in_sun and not sim.ground_contact:
        add_indicator(sim, "Payload operations arc active. ADCS and payload exposure increased.")
    else:
        add_indicator(sim, "Eclipse transit in progress. Reduced payload activity, bus monitoring prioritized.")


def begin_indicator_phase(sim: SimState, event_key: str) -> None:
    event = EVENT_DEFINITIONS[event_key]
    sim.pending_event_key = event_key
    sim.pending_event_name = event["display_name"]
    sim.indicator_timer = random.uniform(28.0, 55.0)
    sim.incident_stage = "INDICATORS"
    sim.incident_stage_summary = "Weak indicators detected. Operators should assess whether behavior is benign drift or hostile manipulation."
    sim.active_scenario = f"Precursor Indicators: {event['display_name']}"
    sim.scenario_summary = event["indicator_messages"][0]
    sim.mission_impact = "No confirmed mission loss yet, but anomaly confidence is rising."
    sim.recommended_action = "Assess secondary data sources and prepare a response before the anomaly escalates."
    sim.outcome_summary = "Incident still unfolding."
    sim.selected_response = "Awaiting operator action."
    sim.last_response_result = "No response submitted."
    sim.last_resolution_source = "NONE"
    sim.autonomous_action_timer = 0.0
    sim.autonomous_action_status = "Autonomous mitigation evaluating low-confidence indicators."
    sim.total_incidents += 1
    add_indicator(sim, random.choice(event["indicator_messages"]))
    add_alert(sim, f"Low-confidence anomaly indicators detected in {event['subsystem']} telemetry.")


def register_attack(sim: SimState, event_key: str) -> None:
    event = EVENT_DEFINITIONS[event_key]
    stamped = f"{time.strftime('%H:%M:%S')} | {event['display_name']} | {event['detail']}"
    sim.last_attack = stamped
    sim.active_scenario = event["display_name"]
    sim.scenario_summary = event["summary"]
    sim.mission_impact = event["impact"]
    sim.recommended_action = event["recommended_action"]
    sim.attack_log.appendleft(stamped)
    sim.incident_stage = "RESPONSE"
    sim.incident_stage_summary = "Confirmed anomaly. Select an operator response before mission impact increases."
    sim.response_deadline = 45.0
    sim.autonomous_action_timer = random.uniform(8.0, 16.0) if sim.autonomous_mitigation_enabled else 0.0
    sim.autonomous_action_status = (
        "Autonomous mitigation preparing a supervised containment action."
        if sim.autonomous_mitigation_enabled
        else "Autonomous mitigation disabled. Awaiting operator decision."
    )
    sim.security_posture = "CONTESTED" if event["severity"] == "NEGATIVE" else "DEGRADED"
    add_alert(sim, f"{event['severity']} security event detected: {event['detail']}")
    add_indicator(sim, f"Escalation observed: {event['console_name']}")
    ui.notify(f"{event['display_name']}: {event['detail']}", type=event["severity"].lower())


def apply_event_effects(sim: SimState, event_key: str) -> None:
    event = EVENT_DEFINITIONS[event_key]
    if event_key == "battery_spoof":
        sim.spoof_timer = event["duration"]
    elif event_key == "comms_jam":
        sim.jam_timer = event["duration"]
    elif event_key == "attitude_replay":
        sim.attitude_timer = event["duration"]
    elif event_key == "safe_mode_abuse":
        sim.safe_mode_timer = event["duration"]
    elif event_key == "payload_malware":
        sim.payload_timer = event["duration"]


def finalize_outcome(sim: SimState, response: str | None, timed_out: bool = False, source: str = "manual") -> None:
    if sim.pending_event_key is None:
        return

    event = EVENT_DEFINITIONS[sim.pending_event_key]
    preferred = event["preferred_responses"]
    used_response = response or "NO RESPONSE"
    sim.selected_response = used_response
    sim.resolved_incidents += 1
    sim.last_resolution_source = source.upper()

    if timed_out:
        sim.last_response_result = "Response window expired."
        sim.outcome_summary = f"Delayed response. {event['risk_if_missed']}"
        sim.resilience_score = max(0, sim.resilience_score - 12)
        sim.mission_continuity = max(0, sim.mission_continuity - 15)
        add_response_log(sim, f"Response timeout during {event['display_name']}.")
        sim.autonomous_action_status = "Autonomous mitigation did not intervene before the response window closed."
    elif used_response in preferred:
        sim.last_response_result = (
            "Autonomous mitigation aligned with recommended containment."
            if source == "autonomous"
            else "Response aligned with recommended mitigation."
        )
        sim.outcome_summary = f"Mitigation effective. Mission impact contained for {event['display_name']}."
        sim.resilience_score = min(100, sim.resilience_score + (3 if source == "autonomous" else 4))
        sim.mission_continuity = max(0, sim.mission_continuity - 2)
        sim.detected_incidents += 1
        if source == "autonomous":
            sim.autonomous_interventions += 1
            sim.autonomous_successes += 1
            sim.autonomous_action_status = "Autonomous mitigation contained the incident before manual intervention."
        else:
            sim.manual_successes += 1
            sim.autonomous_action_status = "Operator-led mitigation completed."
        add_response_log(sim, f"{source.upper()} | {used_response} executed. Incident contained for {event['display_name']}.")
    elif used_response == "CONTINUE OPERATIONS":
        sim.last_response_result = "Operator continued mission operations through anomaly."
        sim.outcome_summary = f"Mission exposure increased. {event['risk_if_missed']}"
        sim.resilience_score = max(0, sim.resilience_score - 14)
        sim.mission_continuity = max(0, sim.mission_continuity - 18)
        if source == "autonomous":
            sim.autonomous_interventions += 1
            sim.autonomous_action_status = "Autonomous policy failed to reduce exposure."
        else:
            sim.autonomous_action_status = "Operator elected to continue mission operations."
        add_response_log(sim, f"{source.upper()} | {used_response} chosen. Mission exposure increased during {event['display_name']}.")
    else:
        sim.last_response_result = "Response partially mitigated the event but was not optimal."
        sim.outcome_summary = f"Partial containment achieved, but residual impact remains for {event['display_name']}."
        sim.resilience_score = max(0, sim.resilience_score - 4)
        sim.mission_continuity = max(0, sim.mission_continuity - 8)
        sim.detected_incidents += 1
        if source == "autonomous":
            sim.autonomous_interventions += 1
            sim.autonomous_action_status = "Autonomous mitigation reduced impact but left residual mission degradation."
        else:
            sim.autonomous_action_status = "Operator response reduced impact but did not fully contain the event."
        add_response_log(sim, f"{source.upper()} | {used_response} executed. Partial containment achieved for {event['display_name']}.")

    sim.incident_stage = "RESOLVED"
    sim.incident_stage_summary = "Incident response complete. Monitor for residual effects and continuing mission degradation."
    sim.response_deadline = 0.0
    sim.autonomous_action_timer = 0.0
    sim.event_cooldown = random.uniform(35.0, 60.0)
    sim.last_event_source = "Threat engine observing post-incident stabilization."


def submit_operator_response(sim: SimState, response: str) -> None:
    if sim.incident_stage != "RESPONSE" or sim.pending_event_key is None:
        add_alert(sim, f"Operator action '{response}' logged with no active response window.")
        return
    finalize_outcome(sim, response, source="manual")


def maybe_run_autonomous_mitigation(sim: SimState) -> None:
    if sim.incident_stage != "RESPONSE" or sim.pending_event_key is None:
        return
    if not sim.autonomous_mitigation_enabled:
        return

    sim.autonomous_action_timer = max(0.0, sim.autonomous_action_timer - 0.2)
    if sim.autonomous_action_timer > 0:
        if sim.autonomous_action_timer < 6.0:
            sim.autonomous_action_status = "Autonomous mitigation finalizing containment recommendation."
        return

    preferred = sorted(EVENT_DEFINITIONS[sim.pending_event_key]["preferred_responses"])[0]
    add_alert(sim, f"Autonomous mitigation executed supervised action: {preferred}.")
    finalize_outcome(sim, preferred, source="autonomous")


def maybe_progress_incident(sim: SimState) -> None:
    active_attack = any(
        [
            sim.spoof_timer > 0,
            sim.jam_timer > 0,
            sim.attitude_timer > 0,
            sim.safe_mode_timer > 0,
            sim.payload_timer > 0,
        ]
    )

    if sim.incident_stage == "INDICATORS" and sim.pending_event_key:
        sim.indicator_timer = max(0.0, sim.indicator_timer - 0.2)
        if int(sim.indicator_timer) in {40, 25, 10}:
            add_indicator(sim, random.choice(EVENT_DEFINITIONS[sim.pending_event_key]["indicator_messages"]))
        if sim.indicator_timer == 0:
            apply_event_effects(sim, sim.pending_event_key)
            register_attack(sim, sim.pending_event_key)

    if sim.incident_stage == "RESPONSE" and sim.pending_event_key:
        sim.response_deadline = max(0.0, sim.response_deadline - 0.2)
        maybe_run_autonomous_mitigation(sim)
        if sim.response_deadline == 0:
            finalize_outcome(sim, None, timed_out=True)

    if sim.incident_stage == "RESOLVED" and not active_attack:
        sim.security_posture = "MONITORED"
        sim.reset_scenario_brief()


def maybe_trigger_autonomous_event(sim: SimState) -> None:
    if sim.event_cooldown > 0:
        sim.event_cooldown = max(0.0, sim.event_cooldown - 0.2)
        return

    if sim.incident_stage in {"INDICATORS", "RESPONSE", "RESOLVED"}:
        return

    if sim.sim_time < sim.next_event_time:
        return

    candidates = ["battery_spoof", "safe_mode_abuse"]
    weights = [0.23, 0.14]

    if sim.ground_contact:
        candidates.append("comms_jam")
        weights.append(0.28)

    if sim.in_sun and not sim.ground_contact:
        candidates.extend(["attitude_replay", "payload_malware"])
        weights.extend([0.20, 0.15])
    else:
        candidates.extend(["attitude_replay", "payload_malware"])
        weights.extend([0.11, 0.09])

    selected_key = random.choices(candidates, weights=weights, k=1)[0]
    begin_indicator_phase(sim, selected_key)
    schedule_next_event(sim)


def update_simulation(sim: SimState) -> None:
    if sim.paused:
        return

    sim.sim_time += 0.2
    orbit_period_seconds = 5400
    orbit_fraction = math.fmod(sim.sim_time / orbit_period_seconds, 1.0)
    sim.orbit_number = int(sim.sim_time // orbit_period_seconds) + 1
    sim.in_sun = orbit_fraction < 0.62
    sim.ground_contact = 0.18 < orbit_fraction < 0.34 or 0.68 < orbit_fraction < 0.82
    update_mission_phase(sim, orbit_fraction)

    power_generation = 165 if sim.in_sun else 0
    bus_load = 88 + random.uniform(-6, 5)
    sim.true_battery_pct = max(
        18.0,
        min(100.0, sim.true_battery_pct + (power_generation - bus_load) * 0.2 / 3600 * 100),
    )
    sim.bus_voltage = 27.1 + (sim.true_battery_pct / 100) * 1.6 + random.uniform(-0.08, 0.08)
    sim.temperature = 7 + (14 if sim.in_sun else -11) + random.uniform(-1.6, 1.6)
    sim.signal_db = 89 + (6 if sim.ground_contact else -18) + random.uniform(-4.5, 4.5)
    sim.attitude_error = max(0.03, 0.12 + random.uniform(-0.03, 0.04))
    sim.data_rate_kbps = 4096 if sim.ground_contact else 128
    sim.payload_state = "IMAGING" if sim.in_sun and not sim.ground_contact else "STANDBY"

    maybe_trigger_autonomous_event(sim)
    maybe_progress_incident(sim)

    if sim.spoof_timer > 0:
        sim.spoof_timer = max(0.0, sim.spoof_timer - 0.2)
        bias = random.uniform(-42.0, -24.0)
        sim.reported_battery_pct = max(4.0, min(100.0, sim.true_battery_pct + bias))
    else:
        sim.reported_battery_pct = sim.true_battery_pct

    if sim.jam_timer > 0:
        sim.jam_timer = max(0.0, sim.jam_timer - 0.2)
        sim.signal_db = random.uniform(18.0, 41.0)
        sim.data_rate_kbps = random.choice([0, 32, 64])
        sim.ground_contact = False

    if sim.attitude_timer > 0:
        sim.attitude_timer = max(0.0, sim.attitude_timer - 0.2)
        sim.attitude_error = random.uniform(1.6, 4.9)
        sim.payload_state = "SAFE-HOLD"

    if sim.safe_mode_timer > 0:
        sim.safe_mode_timer = max(0.0, sim.safe_mode_timer - 0.2)
        sim.mode = "SAFE"
        sim.payload_state = "SAFE-HOLD"
        sim.data_rate_kbps = 0

    if sim.payload_timer > 0:
        sim.payload_timer = max(0.0, sim.payload_timer - 0.2)
        sim.payload_state = "QUARANTINED"
        sim.data_rate_kbps = min(sim.data_rate_kbps, 64)
        sim.mode = "DEGRADED"

    telemetry_gap = abs(sim.reported_battery_pct - sim.true_battery_pct)
    if sim.safe_mode_timer > 0 or sim.signal_db < 30 or sim.attitude_error > 3.0:
        sim.mode = "SAFE"
    elif sim.payload_timer > 0 or sim.true_battery_pct < 28 or telemetry_gap > 15:
        sim.mode = "DEGRADED"
    else:
        sim.mode = "NOMINAL"

    packet = {
        "time": time.strftime("%H:%M:%S"),
        "orbit": sim.orbit_number,
        "phase": "SUN" if sim.in_sun else "ECLIPSE",
        "contact": "UP" if sim.ground_contact else "OUT",
        "soc_true": round(sim.true_battery_pct, 1),
        "soc_tlm": round(sim.reported_battery_pct, 1),
        "signal": round(sim.signal_db, 1),
        "att_err": round(sim.attitude_error, 2),
        "mode": sim.mode,
    }
    sim.packets.appendleft(packet)
