NOTES_COLUMNS = [
    {"name": "term", "label": "TERM", "field": "term"},
    {"name": "definition", "label": "DEFINITION", "field": "definition"},
]

NOTES_ROWS = [
    {
        "term": "Telemetry",
        "definition": "The stream of health and status data sent from the spacecraft to the ground.",
    },
    {
        "term": "State of Charge",
        "definition": "An estimate of how full the battery is, usually shown as a percentage.",
    },
    {
        "term": "Ground Pass",
        "definition": "The period when the satellite is in view of a ground station and can communicate.",
    },
    {
        "term": "ACS / Attitude Control",
        "definition": "The subsystem that controls where the spacecraft is pointed.",
    },
    {
        "term": "Safe-Hold",
        "definition": "A protective mode that limits operations until the spacecraft is stable again.",
    },
    {
        "term": "Payload",
        "definition": "The mission equipment on the spacecraft, such as an imaging sensor or other instrument.",
    },
    {
        "term": "Bus Mode",
        "definition": "The overall operating state of the spacecraft platform, such as nominal, degraded, or safe.",
    },
]

NOTES_LOOKUP = {row["term"]: row["definition"] for row in NOTES_ROWS}
