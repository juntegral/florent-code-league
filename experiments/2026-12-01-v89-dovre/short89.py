"""v89: one compact block per game from server_table.txt (srv89.py output). python3 -I short89.py server_table.txt [A|B]"""
import re
import sys

seat = sys.argv[2] if len(sys.argv) > 2 else "B"
for b in open(sys.argv[1]).read().split('== ')[1:]:
    L = b.splitlines()
    h = L[0]
    if ' seat %s ' % seat not in h:
        continue
    col = L[1].split('|')[0].replace('  Ti col us/them ', '')
    hv = L[2].replace('  Ti harv alive us/them ', '')
    core = L[3].split('|')[0].replace('  our core first hit ', '')
    sp = re.search(r'their spikes on our half (\d+) \(first r(\S+)\) launchers (\d+) \| our spikes on their half (\d+) \| '
                   r'builders max us/them (\S+)', L[8])
    st = re.search(r'no-income rounds r100-end (\S+), longest (\d+) from r(\S+) \| stock r200 (\d+) r500 (\d+)', L[9])
    print(h)
    print('   col', col, '|| harv', hv)
    print('   hit', core, '| espikes/first/lau/ourspikes/bld', sp.groups() if sp else L[8], '| starve0/longest/from/st200/st500',
          st.groups() if st else L[9])
    print('   ', L[6].strip()[:170])
    print('   ', L[7].strip()[:170])
    print('   ', L[4].strip()[:200])
