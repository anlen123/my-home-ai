import subprocess,sys,pathlib,os
adb=str(pathlib.Path(__file__).parent/'platform-tools'/'adb.exe')
cmd='run-as com.termux /system/bin/sh -s'
init='''export PREFIX=/data/data/com.termux/files/usr HOME=/data/data/com.termux/files/home
export PATH=$PREFIX/bin:/system/bin TMPDIR=$PREFIX/tmp LANG=C.UTF-8 TERM=xterm SHELL=$PREFIX/bin/bash
export LD_PRELOAD=$PREFIX/lib/libtermux-exec.so
cd $HOME || exit 1
exec $PREFIX/bin/bash -s <<'TXEOF'
'''
sys.exit(subprocess.run([adb,'-s',os.environ['PAD_SERIAL'],'shell','-T',cmd],input=(init+sys.argv[1]+'\nTXEOF\n').encode()).returncode)
