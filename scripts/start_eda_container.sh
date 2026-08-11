#!/usr/bin/env bash
# Starts (or reattaches to) the IIC-OSIC-TOOLS container that provides the
# full FOSS EDA toolchain (magic, netgen, klayout, xschem, ngspice, yosys,
# openroad, opensta, iverilog, openvaf -- see docs/eda-toolchain.md) this
# repository is designed against. Most of these have no usable native
# package on this machine: yosys has no Rocky/EL10 package at all, and
# xschem/magic/netgen need a from-source build -- see
# docs/eda-toolchain.md's "Native install" section for why the container
# is the fast path instead.
#
# IMPORTANT: `wizard.py` and `eda_tools.py check` only ever see tools on
# their own process's PATH. Running them on the host will never see
# anything installed inside the container -- the two are separate
# environments connected only by the bind-mounted repository, not by
# PATH. Always launch the wizard *inside* the container (this script's
# --wizard flag does that) when you need its Toolchain tab, or any
# EDA-tool invocation, to see real tools.
#
# Deliberately does not delegate to IIC-OSIC-TOOLS/start_vnc.sh when the
# container already exists: that script drops into an interactive
# "press s to start / r to remove" /dev/tty prompt in that case, which
# hangs when run non-interactively. This script checks container state
# itself first and only ever calls start_vnc.sh for the create case.
#
# Access note: rootless Podman's pasta network backend publishes the
# VNC webserver port as an IPv6 wildcard socket, and connections via
# real IPv6 loopback (::1) get reset -- only plain IPv4 (127.0.0.1)
# actually works. Browsers resolve "localhost" to ::1 first and
# surface that reset as a connection error. Always use the 127.0.0.1
# URL this script prints, not "localhost".
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IIC_OSIC_TOOLS_DIR="${IIC_OSIC_TOOLS_DIR:-$HOME/eda/IIC-OSIC-TOOLS}"
CONTAINER_ENGINE="${CONTAINER_ENGINE:-podman}"
CONTAINER_USER_ID="$(id -u)"
CONTAINER_NAME="iic-osic-tools_xvnc_uid_${CONTAINER_USER_ID}"
WEBSERVER_PORT="${WEBSERVER_PORT:-8080}"
VNC_PW="${VNC_PW:-abc123}"
# Parent of this repository, so the container sees it at /foss/designs/openmempdk.
DESIGNS="${DESIGNS:-$(dirname "$REPO_ROOT")}"

if [ ! -d "$IIC_OSIC_TOOLS_DIR" ]; then
	echo "[ERROR] $IIC_OSIC_TOOLS_DIR not found." >&2
	echo "[HINT] git clone https://github.com/iic-jku/IIC-OSIC-TOOLS.git $IIC_OSIC_TOOLS_DIR" >&2
	exit 1
fi

if "${CONTAINER_ENGINE}" ps --format '{{.Names}}' | grep -Fxq "${CONTAINER_NAME}"; then
	echo "[INFO] ${CONTAINER_NAME} is already running."
elif "${CONTAINER_ENGINE}" ps -a --format '{{.Names}}' | grep -Fxq "${CONTAINER_NAME}"; then
	echo "[INFO] ${CONTAINER_NAME} exists but is stopped -- starting it."
	"${CONTAINER_ENGINE}" start "${CONTAINER_NAME}" > /dev/null
else
	echo "[INFO] ${CONTAINER_NAME} does not exist -- creating it."
	(
		cd "$IIC_OSIC_TOOLS_DIR"
		export CONTAINER_ENGINE DESIGNS WEBSERVER_PORT VNC_PW
		export CONTAINER_USER="${CONTAINER_USER_ID}"
		# label=disable: this host has SELinux Enforcing, and start_vnc.sh's
		# bind mount doesn't set :z/:Z, so without this the container gets
		# Permission denied on the entire $DESIGNS mount (see session.md).
		export DOCKER_EXTRA_PARAMS="--security-opt label=disable ${DOCKER_EXTRA_PARAMS:-}"
		./start_vnc.sh
	)
fi

echo "[INFO] VNC session: http://127.0.0.1:${WEBSERVER_PORT}/?password=${VNC_PW}  (NOT the 'localhost' form -- see header comment)"

if [ "${1:-}" = "--wizard" ]; then
	if "${CONTAINER_ENGINE}" exec "${CONTAINER_NAME}" pgrep -f wizard.py > /dev/null 2>&1; then
		echo "[INFO] wizard.py is already running inside the container."
	else
		echo "[INFO] Launching wizard.py inside the container ..."
		"${CONTAINER_ENGINE}" exec -d -e DISPLAY=:1 -w /foss/designs/openmempdk "${CONTAINER_NAME}" python3 wizard.py
	fi
fi
