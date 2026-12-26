set -eu
export PROOT_NO_SECCOMP=1
umask 077
proot-distro install /data/local/tmp/pad-ha.tar --name padha > install-ha.log 2>&1 || { tail -c 1400 install-ha.log; exit 1; }
proot-distro login padha --isolated --bind "$HOME/ha:/config" --work-dir /config -- /usr/local/bin/python3 -c 'from homeassistant.const import __version__; print(__version__); import socket;print(socket.gethostbyname("pypi.org"))'
