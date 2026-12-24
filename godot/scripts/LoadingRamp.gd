extends RefCounted
## Opuszczane rampy śmigłowców: węzeł, kąt otwarcia i odległość progu od zawiasu w metrach.
const SPECS := {
	"su_mi8_med": {"node": "medical_ramp", "open": deg_to_rad(-40.0), "reach": 2.9},
	"us_ch47c": {"node": "cargo_ramp", "open": deg_to_rad(-51.0), "reach": 3.45},
}
