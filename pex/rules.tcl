# OpenMemPDK parasitic extraction placeholder -- GENERATED FILE - do not hand edit. Source of truth is rules_db/; regenerate via scripts/pdk_wizard (see docs/ADR/0002-rule-database-and-pdk-wizard.md).
namespace eval ::openmempdk::pex {
    variable sheet_resistance
    array set sheet_resistance {
        M1 ""
        M2 ""
    }

    variable contact_resistance
    array set contact_resistance {
        MEMVIA ""
        SELECTOR_PATH ""
    }

    variable fringe_capacitance
    array set fringe_capacitance {
        M1_to_MEMOX ""
        MEMOX_to_M2 ""
    }

    variable broadside_capacitance
    array set broadside_capacitance {
        M1_to_M2 ""
    }

    variable overlap_capacitance
    array set overlap_capacitance {
        MEM_STACK ""
    }

    variable mutual_capacitance
    array set mutual_capacitance {
        ROW_to_COL ""
    }

    variable line_resistance_per_length
    array set line_resistance_per_length {
        ROW_to_COL ""
    }

    proc describe {} {
        return {
            TODO: populate sheet resistance, contact resistance, fringe/broadside/
            overlap capacitance, mutual capacitance, and line resistance from
            validated data. See rules_db/extraction_parameters.yaml.
        }
    }
}
