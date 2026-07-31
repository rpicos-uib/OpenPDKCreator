# OpenMemPDK LVS setup -- GENERATED FILE - do not hand edit. Source of truth is rules_db/devices.yaml; regenerate via scripts/pdk_wizard (see docs/ADR/0003-device-recognition-rules.md).
# Native devices' actual extraction procedures are each device's real,
# hand-authored `extracted` view -- cells/<device>/extracted/<device>.tcl
# -- source them separately; they are not part of this generated file.
# See docs/ADR/0005-lvs-extraction-procedures-are-hand-authored.md and
# docs/ADR/0006-extracted-view-per-cell.md.
namespace eval ::openmempdk::lvs {
    variable device_ports
    array set device_ports {
        MEM {BE TE}
        MEMSER {}
        MEMPAR {}
        MEMANTI {}
        MEM1T1R {}
        MEMXBAR {}
    }

    proc describe_memser_composition {} {
        return "MEMSER is a hierarchical composition of MEM"
    }

    proc describe_mempar_composition {} {
        return "MEMPAR is a hierarchical composition of MEM"
    }

    proc describe_memanti_composition {} {
        return "MEMANTI is a hierarchical composition of MEM and MEM"
    }

    proc describe_mem1t1r_composition {} {
        return "MEM1T1R is a hierarchical composition of MEM"
    }

    proc describe_memxbar_composition {} {
        return "MEMXBAR is a hierarchical composition of MEM"
    }

    proc describe_mapping {} {
        return {
            M1 + MEMOX + M2 becomes MEM with BE on M1 and TE on M2
        }
    }
}
