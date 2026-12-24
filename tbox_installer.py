# T-Box installer 2.1.0: moves this T-Box from the old script to the platform scripts.
# Downloads the package, checks its SHA-256, writes the scripts, restarts into them.
import uos
import utime
import uhashlib
import ubinascii
import request
import net
import checkNet
from misc import Power

URL = 'https://iddvdpqixslpsvfrlcmn.supabase.co/storage/v1/object/public/fw/tbox-install/pkg-2.1.0-e449bc6f.bin'
SHA = 'e449bc6f1089dda6c194315dcf94663f9d46e188087de5fd0f957c1f83d3773f'
SIZE = 34007
APN = 'dialogbb'
PKG = '/usr/_pkg.bin'


def log(*a):
    print('[installer]', *a)


def rm(p):
    try:
        uos.remove(p)
    except Exception:
        pass


def fetch():
    r = request.get(URL, timeout=60)
    if r.status_code != 200:
        raise Exception('HTTP %d' % r.status_code)
    h = uhashlib.sha256()
    n = 0
    with open(PKG, 'wb') as f:
        for c in r.content:
            if isinstance(c, str):
                c = c.encode()
            f.write(c)
            h.update(c)
            n += len(c)
    if n != SIZE or ubinascii.hexlify(h.digest()).decode() != SHA:
        raise Exception('bad download (%d bytes)' % n)
    with open(PKG, 'rb') as f:
        return f.read()


def install(data):
    nl = data.find(b'\n')
    if data[:nl].split(b' ')[0] != b'NKVI1':
        raise Exception('not an installer package')
    i, names = nl + 1, []
    while i < len(data):
        j = data.find(b'\n', i)
        name, size = data[i:j].decode().split(' ')
        size = int(size)
        body = data[j + 1:j + 1 + size]
        with open('/usr/' + name + '.new', 'wb') as f:
            f.write(body)
        if uos.stat('/usr/' + name + '.new')[6] != size:
            raise Exception('write failed ' + name)
        names.append(name)
        i = j + 1 + size
    for p in ('/usr/ota_ok.txt', '/usr/ota_boots.txt', '/usr/ota_bad.txt'):
        rm(p)
    names.sort(key=lambda x: x == 'main.py')      # main.py (this file) last
    for name in names:
        p = '/usr/' + name
        try:
            uos.rename(p + '.new', p)
        except Exception:
            rm(p)
            uos.rename(p + '.new', p)
        log('installed', name)


log('start')
try:
    if APN:
        net.setApn(APN, 0)
except Exception as e:
    log('APN', e)
up = False
for _ in range(3):
    st, sub = checkNet.wait_network_connected(60)
    if st == 3 and sub == 1:
        up = True
        break
done = False
for attempt in range(5):
    if not up:
        break
    try:
        install(fetch())
        done = True
        break
    except Exception as e:
        log('attempt', attempt + 1, 'failed:', e)
        utime.sleep(20)
rm(PKG)
log('done, restarting' if done else 'will try again after restart')
utime.sleep(2 if done else 60)
Power.powerRestart()
