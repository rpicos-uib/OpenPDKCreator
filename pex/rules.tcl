# OpenMemPDK parasitic extraction placeholder
namespace eval ::openmempdk::pex {
    # Leave numerical values blank until measured or literature-backed data is available.
    variable sheet_resistance
    array set sheet_resistance {
        M1 ""
        M2 ""
    }

    variable contact_resistance
    array set contact_resistance {
        MEMVIA ""
    }

    variable fringe_capacitance
    array set fringe_capacitance {
        M1_MEMOX ""
        MEMOX_M2 ""
    }

    variable crossbar_line_resistance ""
    variable mutual_capacitance ""

    proc describe {} {
        return {
            TODO: populate sheet resistance, contact resistance, fringe capacitance,
            crossbar line resistance, and mutual capacitance from validated data.
        }
    }
}
