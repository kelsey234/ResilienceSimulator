from nicegui import ui

from attacks import RESPONSE_OPTIONS, add_alert, schedule_next_event, submit_operator_response, update_simulation
from notes import NOTES_COLUMNS, NOTES_LOOKUP, NOTES_ROWS
from sim_state import SimState


sim = SimState()

pause_button = None
packet_table = None
attack_log_view = None
alert_log_view = None
response_log_view = None
help_dialog = None
help_term_label = None
help_definition_label = None


def toggle_autonomous_mitigation() -> None:
    sim.autonomous_mitigation_enabled = not sim.autonomous_mitigation_enabled
    sim.autonomous_action_status = (
        "Autonomous mitigation enabled. Supervised containment actions may trigger during response windows."
        if sim.autonomous_mitigation_enabled
        else "Autonomous mitigation disabled. Operator-only response mode active."
    )
    add_alert(
        sim,
        "Autonomous mitigation enabled by operator."
        if sim.autonomous_mitigation_enabled
        else "Autonomous mitigation disabled by operator.",
    )


def open_note(term: str) -> None:
    definition = NOTES_LOOKUP.get(term, "No definition available.")
    help_term_label.set_text(term)
    help_definition_label.set_text(definition)
    help_dialog.open()


def add_metric_header(label: str, note_term: str | None = None) -> None:
    with ui.row().classes("items-center gap-1"):
        ui.label(label).classes("metric-label")
        if note_term:
            ui.button("?", on_click=lambda _, term=note_term: open_note(term)).props("flat dense round").classes(
                "help-chip text-cyan-200"
            )


def toggle_pause() -> None:
    sim.paused = not sim.paused
    pause_button.text = "Resume Sim" if sim.paused else "Pause Sim"
    add_alert(sim, "Simulation paused by operator." if sim.paused else "Simulation resumed by operator.")


def handle_response(response: str) -> None:
    submit_operator_response(sim, response)


def render_attack_log() -> None:
    lines = list(sim.attack_log) or ["No attack injections recorded."]
    attack_log_view.content = "\n".join(f"- {line}" for line in lines)
    attack_log_view.update()


def render_alert_log() -> None:
    lines = list(sim.alert_log)
    alert_log_view.content = "\n".join(f"- {line}" for line in lines)
    alert_log_view.update()


def render_response_log() -> None:
    lines = list(sim.response_log)
    response_log_view.content = "\n".join(f"- {line}" for line in lines)
    response_log_view.update()


def refresh_ui() -> None:
    packet_table.rows = list(sim.packets)
    packet_table.update()
    render_attack_log()
    render_alert_log()
    render_response_log()


ui.add_head_html(
    """
    <style>
        body {
            background: linear-gradient(180deg, #081018 0%, #09131c 100%);
            color: #d5e7ef;
            font-family: "Segoe UI", Bahnschrift, sans-serif;
        }
        .ops-shell {
            max-width: 1820px;
            margin: 0 auto;
        }
        .top-strip {
            background: rgba(7, 14, 21, 0.92);
            border: 1px solid rgba(109, 147, 170, 0.20);
            border-radius: 4px;
            padding: 0.85rem 1rem;
        }
        .ops-panel {
            background: rgba(9, 16, 24, 0.94);
            border: 1px solid rgba(109, 147, 170, 0.20);
            border-radius: 4px;
            box-shadow: none;
        }
        .section-title {
            letter-spacing: 0.16em;
            text-transform: uppercase;
            color: #88a5b5;
            font-size: 0.68rem;
            font-family: Consolas, "Cascadia Code", monospace;
        }
        .metric-value {
            font-family: Consolas, "Cascadia Code", monospace;
            font-size: 1.35rem;
            font-weight: 700;
            color: #e8f3f8;
        }
        .metric-label {
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #7fa1b2;
            font-size: 0.68rem;
            font-family: Consolas, "Cascadia Code", monospace;
        }
        .status-chip {
            border: 1px solid rgba(109, 147, 170, 0.22);
            border-radius: 3px;
            padding: 0.35rem 0.7rem;
            background: rgba(11, 24, 36, 0.92);
            font-size: 0.74rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            font-family: Consolas, "Cascadia Code", monospace;
        }
        .console-cell {
            border: 1px solid rgba(109, 147, 170, 0.14);
            border-radius: 3px;
            padding: 0.7rem 0.8rem;
            background: rgba(7, 14, 21, 0.65);
        }
        .notes-expansion {
            border: 1px solid rgba(109, 147, 170, 0.16);
            border-radius: 4px;
            background: rgba(7, 14, 21, 0.72);
        }
        .help-chip {
            min-width: 1.4rem;
            min-height: 1.4rem;
            border: 1px solid rgba(109, 147, 170, 0.22);
            background: rgba(11, 24, 36, 0.9);
            font-size: 0.72rem;
            line-height: 1rem;
        }
        .event-feed {
            font-family: Consolas, "Cascadia Code", monospace;
            font-size: 0.82rem;
        }
        .operator-strip {
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: 0.5rem;
        }
        .strip-box {
            border: 1px solid rgba(109, 147, 170, 0.16);
            border-radius: 3px;
            padding: 0.55rem 0.65rem;
            background: rgba(7, 14, 21, 0.68);
        }
        .response-button {
            width: 100%;
            border-radius: 3px;
            min-height: 2.6rem;
            font-family: Consolas, "Cascadia Code", monospace;
            letter-spacing: 0.06em;
            font-size: 0.76rem;
        }
        .q-table {
            background: transparent !important;
        }
        .q-table thead tr,
        .q-table tbody td {
            background: transparent !important;
            color: #d7e8ef !important;
            font-family: Consolas, "Cascadia Code", monospace;
            font-size: 0.78rem;
        }
        .q-table th {
            color: #8fb0bf !important;
            font-size: 0.68rem;
            letter-spacing: 0.12em;
            font-family: Consolas, "Cascadia Code", monospace;
        }
    </style>
    """
)

with ui.column().classes("ops-shell w-full px-3 py-3 gap-3"):
    with ui.dialog() as help_dialog, ui.card().classes("ops-panel w-[34rem] p-4 gap-3"):
        ui.label("Reference Note").classes("section-title")
        help_term_label = ui.label("Term").classes("text-lg text-slate-100 font-semibold")
        help_definition_label = ui.label("Definition").classes("text-sm text-slate-300 leading-6")
        ui.button("Close", on_click=help_dialog.close).classes("bg-slate-700 hover:bg-slate-600 text-white px-4 py-2")

    with ui.row().classes("top-strip w-full items-center justify-between"):
        with ui.column().classes("gap-0"):
            ui.label("AFRL ORBITAL RESILIENCE SIMULATOR").classes(
                "text-2xl font-bold tracking-[0.20em] text-slate-100"
            )
            ui.label("Mission operations console").classes("text-sm text-slate-400")
        with ui.row().classes("gap-2 items-center"):
            ui.label().bind_text_from(sim, "mode", lambda v: f"BUS MODE {v}").classes("status-chip")
            ui.label().bind_text_from(sim, "security_posture", lambda v: f"SECURITY {v}").classes("status-chip")
            ui.label().bind_text_from(sim, "incident_stage", lambda v: f"STAGE {v}").classes("status-chip")
            ui.label().bind_text_from(sim, "ground_contact", lambda v: f"LINK {'UP' if v else 'OUT'}").classes("status-chip")
            ui.label().bind_text_from(
                sim,
                "autonomous_mitigation_enabled",
                lambda v: f"AUTO-MIT {'ON' if v else 'OFF'}",
            ).classes("status-chip")
            pause_button = ui.button("Pause Sim", on_click=toggle_pause).classes(
                "bg-slate-700 hover:bg-slate-600 text-white px-4 py-2 rounded-sm"
            )

    with ui.row().classes("operator-strip w-full"):
        with ui.column().classes("strip-box gap-1"):
            ui.label("Orbit").classes("section-title")
            ui.label().bind_text_from(sim, "orbit_number", lambda v: f"{v:02d}").classes("metric-value")
        with ui.column().classes("strip-box gap-1"):
            ui.label("Mission Time").classes("section-title")
            ui.label().bind_text_from(sim, "sim_time", lambda v: f"T+{v / 60:05.1f} MIN").classes("metric-value")
        with ui.column().classes("strip-box gap-1"):
            ui.label("Mission Phase").classes("section-title")
            ui.label().bind_text_from(sim, "mission_phase").classes("metric-value text-cyan-200")
        with ui.column().classes("strip-box gap-1"):
            ui.label("Phase Remaining").classes("section-title")
            ui.label().bind_text_from(sim, "phase_time_remaining", lambda v: f"{v / 60:04.1f} MIN").classes("metric-value")
        with ui.column().classes("strip-box gap-1"):
            ui.label("Payload State").classes("section-title")
            ui.label().bind_text_from(sim, "payload_state").classes("metric-value")
        with ui.column().classes("strip-box gap-1"):
            ui.label("Data Rate").classes("section-title")
            ui.label().bind_text_from(sim, "data_rate_kbps", lambda v: f"{v:04.0f} KBPS").classes("metric-value")

    with ui.row().classes("w-full gap-3 items-start"):
        with ui.column().classes("w-[22rem] gap-3"):
            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Subsystem Status").classes("section-title")
                with ui.grid(columns=2).classes("w-full gap-3"):
                    with ui.column().classes("console-cell gap-1"):
                        add_metric_header("Battery Truth", "State of Charge")
                        ui.label().bind_text_from(sim, "true_battery_pct", lambda v: f"{v:04.1f}%").classes("metric-value text-emerald-300")
                    with ui.column().classes("console-cell gap-1"):
                        add_metric_header("Telemetry SOC", "Telemetry")
                        ui.label().bind_text_from(sim, "reported_battery_pct", lambda v: f"{v:04.1f}%").classes("metric-value text-amber-300")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Bus Voltage").classes("metric-label")
                        ui.label().bind_text_from(sim, "bus_voltage", lambda v: f"{v:04.2f} V").classes("metric-value text-sky-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Structure Temp").classes("metric-label")
                        ui.label().bind_text_from(sim, "temperature", lambda v: f"{v:04.1f} C").classes("metric-value text-orange-200")
                    with ui.column().classes("console-cell gap-1"):
                        add_metric_header("Attitude Error", "ACS / Attitude Control")
                        ui.label().bind_text_from(sim, "attitude_error", lambda v: f"{v:0.2f} DEG").classes("metric-value text-rose-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Downlink Margin").classes("metric-label")
                        ui.label().bind_text_from(sim, "signal_db", lambda v: f"{v:0.1f} DB").classes("metric-value text-cyan-200")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Threat Environment").classes("section-title")
                with ui.grid(columns=2).classes("w-full gap-3"):
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Threat Model").classes("metric-label")
                        ui.label().bind_text_from(sim, "threat_model").classes("metric-value text-rose-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Expected Activity").classes("metric-label")
                        ui.label().bind_text_from(sim, "expected_activity").classes("metric-value text-amber-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Next Event Window").classes("metric-label")
                        ui.label().bind_text_from(sim, "next_event_time", lambda v: f"T+{v / 60:05.1f} MIN").classes("metric-value text-cyan-100")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Threat Engine").classes("metric-label")
                        ui.label().bind_text_from(sim, "last_event_source").classes("text-sm text-slate-300 leading-6")
                ui.label("Recent Indicators").classes("section-title mt-2")
                ui.markdown().bind_content_from(sim, "recent_indicators", lambda rows: "\n".join(f"- {row}" for row in rows)).classes(
                    "event-feed text-slate-200 leading-7"
                )

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Response Scoring").classes("section-title")
                with ui.grid(columns=2).classes("w-full gap-3"):
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Resilience Score").classes("metric-label")
                        ui.label().bind_text_from(sim, "resilience_score", lambda v: f"{v:03d}").classes("metric-value text-emerald-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Mission Continuity").classes("metric-label")
                        ui.label().bind_text_from(sim, "mission_continuity", lambda v: f"{v:03d}").classes("metric-value text-cyan-200")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Detected Incidents").classes("metric-label")
                        ui.label().bind_text_from(sim, "detected_incidents", lambda v: f"{v:02d}").classes("metric-value")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Resolved Incidents").classes("metric-label")
                        ui.label().bind_text_from(sim, "resolved_incidents", lambda v: f"{v:02d}").classes("metric-value")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Manual Successes").classes("metric-label")
                        ui.label().bind_text_from(sim, "manual_successes", lambda v: f"{v:02d}").classes("metric-value text-cyan-100")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Autonomous Successes").classes("metric-label")
                        ui.label().bind_text_from(sim, "autonomous_successes", lambda v: f"{v:02d}").classes("metric-value text-emerald-100")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Autonomous Interventions").classes("metric-label")
                        ui.label().bind_text_from(sim, "autonomous_interventions", lambda v: f"{v:02d}").classes("metric-value")
                    with ui.column().classes("console-cell gap-1"):
                        ui.label("Last Resolution Source").classes("metric-label")
                        ui.label().bind_text_from(sim, "last_resolution_source").classes("metric-value text-amber-100")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Reference").classes("section-title")
                with ui.expansion("Open Reference Notes", icon="menu_book").classes("notes-expansion w-full"):
                    notes_table = ui.table(columns=NOTES_COLUMNS, rows=NOTES_ROWS, row_key="term", pagination=5)
                    notes_table.classes("w-full text-sm")

        with ui.column().classes("flex-1 gap-3"):
            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Operator Alerts").classes("section-title")
                alert_log_view = ui.markdown().classes("event-feed text-slate-200 leading-7")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Telemetry Frames").classes("section-title")
                columns = [
                    {"name": "time", "label": "UTC", "field": "time"},
                    {"name": "orbit", "label": "ORBIT", "field": "orbit"},
                    {"name": "phase", "label": "PHASE", "field": "phase"},
                    {"name": "contact", "label": "LINK", "field": "contact"},
                    {"name": "soc_true", "label": "SOC TRUE", "field": "soc_true"},
                    {"name": "soc_tlm", "label": "SOC TLM", "field": "soc_tlm"},
                    {"name": "signal", "label": "SIG dB", "field": "signal"},
                    {"name": "att_err", "label": "ERR deg", "field": "att_err"},
                    {"name": "mode", "label": "MODE", "field": "mode"},
                ]
                packet_table = ui.table(columns=columns, rows=[], row_key="time", pagination=12)
                packet_table.classes("w-full text-sm")

        with ui.column().classes("w-[26rem] gap-3"):
            with ui.card().classes("ops-panel w-full p-3 gap-2"):
                ui.label("Workflow State").classes("section-title")
                ui.label().bind_text_from(sim, "incident_stage").classes("metric-value text-amber-100")
                ui.label().bind_text_from(sim, "incident_stage_summary").classes("text-sm text-slate-300 leading-6")

            with ui.card().classes("ops-panel w-full p-3 gap-2"):
                ui.label("Current Anomaly").classes("section-title")
                with ui.row().classes("items-center gap-2"):
                    ui.label().bind_text_from(sim, "active_scenario").classes("text-base text-slate-100 font-semibold tracking-[0.08em]")
                    ui.button("?", on_click=lambda: open_note("Bus Mode")).props("flat dense round").classes("help-chip text-cyan-200")
                ui.label().bind_text_from(sim, "scenario_summary").classes("text-sm text-slate-300 leading-6")
                ui.separator().classes("bg-slate-700")
                ui.label("Mission Impact").classes("section-title")
                ui.label().bind_text_from(sim, "mission_impact").classes("text-sm text-amber-100 leading-6")
                ui.label("Recommended Operator Action").classes("section-title mt-2")
                ui.label().bind_text_from(sim, "recommended_action").classes("text-sm text-emerald-100 leading-6")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Operator Response").classes("section-title")
                ui.button("Toggle Autonomous Mitigation", on_click=toggle_autonomous_mitigation).classes(
                    "response-button bg-indigo-700 hover:bg-indigo-600 text-white"
                )
                ui.label().bind_text_from(sim, "autonomous_action_status").classes("text-sm text-slate-300 leading-6")
                ui.label().bind_text_from(
                    sim,
                    "response_deadline",
                    lambda v: f"Response Window Remaining: {v:04.1f} sec" if sim.incident_stage == "RESPONSE" else "Response Window: Inactive",
                ).classes("metric-label")
                with ui.grid(columns=2).classes("w-full gap-2"):
                    for response in RESPONSE_OPTIONS:
                        ui.button(response, on_click=lambda _, choice=response: handle_response(choice)).classes(
                            "response-button bg-slate-700 hover:bg-slate-600 text-white"
                        )

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Outcome Summary").classes("section-title")
                ui.label().bind_text_from(sim, "outcome_summary").classes("text-sm text-cyan-100 leading-6")
                ui.label("Last Response Result").classes("section-title mt-2")
                ui.label().bind_text_from(sim, "last_response_result").classes("text-sm text-slate-300 leading-6")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Response Log").classes("section-title")
                response_log_view = ui.markdown().classes("event-feed text-slate-200 leading-7")

            with ui.card().classes("ops-panel w-full p-3 gap-3"):
                ui.label("Event History").classes("section-title")
                attack_log_view = ui.markdown().classes("event-feed text-slate-200 leading-7")


schedule_next_event(sim)
ui.timer(0.2, lambda: update_simulation(sim))
ui.timer(0.5, refresh_ui)
ui.timer(0.1, refresh_ui, once=True)

ui.run(title="AFRL Orbital Resilience Simulator", dark=True, reload=False, port=8080)
