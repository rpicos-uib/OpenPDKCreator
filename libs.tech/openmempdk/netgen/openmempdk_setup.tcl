# Netgen setup wrapper for OpenMemPDK
set setup_dir [file dirname [file normalize [info script]]]
set repo_root [file normalize [file join $setup_dir .. .. ..]]

# Source the canonical LVS setup so tool users have a stable entry point under
# libs.tech while repository authors edit the human-facing file in lvs/.
source [file join $repo_root lvs setup.tcl]
