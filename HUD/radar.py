#!/usr/bin/env python3  
# radar.py — read-only nástroj pre theHunter (lokálny server experiment)  
# Číta pamäť klienta cez ReadProcessMemory. Nič nezapisuje.  
# Adresy platia len pre exe SHA256 26fa3b67... (Steam build od novembra 2026).  
  
import ctypes, struct, math, time, sys, hashlib  
from ctypes import wintypes  
  
PROCESS_VM_READ = 0x0010  
PROCESS_QUERY_INFORMATION = 0x0400  
  
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)  
psapi = ctypes.WinDLL('psapi', use_last_error=True)  
  
# ---------- overenie exe ----------  
  
KNOWN_SHA256 = "26fa3b677cd40f2ed5ad1957dd88993d30be232fd9eb8ed57252f796796f2d3a"  
  
def check_exe(path):  
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()  
    if h != KNOWN_SHA256:  
        print(f"VAROVANIE: exe hash {h[:16]}... != známy build — offsety môžu byť neplatné")  
    else:  
        print("exe hash OK — známy build")  
  
# ---------- pamäť ----------  
  
class Mem:  
    def __init__(self, exe_name="theHunter.exe"):  
        self.pid = self._find_pid(exe_name)  
        self.h = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, self.pid)  
        if not self.h:  
            raise SystemExit(f"OpenProcess zlyhal (spusti ako admin?) err={ctypes.get_last_error()}")  
        self.base = self._module_base(exe_name)  
        print(f"pid={self.pid} base=0x{self.base:X}")  
  
    def _find_pid(self, name):  
        # jednoduchý snapshot cez CreateToolhelp32Snapshot  
        TH32CS_SNAPPROCESS = 0x2  
        class PROCESSENTRY32(ctypes.Structure):  
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),  
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),  
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),  
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),  
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_char * 260)]  
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)  
        e = PROCESSENTRY32(); e.dwSize = ctypes.sizeof(e)  
        ok = kernel32.Process32First(snap, ctypes.byref(e))  
        while ok:  
            if e.szExeFile.decode(errors='ignore').lower() == name.lower():  
                kernel32.CloseHandle(snap); return e.th32ProcessID  
            ok = kernel32.Process32Next(snap, ctypes.byref(e))  
        kernel32.CloseHandle(snap)  
        raise SystemExit(f"proces {name} nenájdený — je hra spustená?")  
  
    def _module_base(self, name):  
        # EnumProcessModules → prvý modul = exe base  
        arr = (wintypes.HMODULE * 1024)()  
        needed = wintypes.DWORD()  
        psapi.EnumProcessModules(self.h, arr, ctypes.sizeof(arr), ctypes.byref(needed))  
        return arr[0]  
  
    def read(self, addr, size):  
        buf = (ctypes.c_byte * size)()  
        n = ctypes.c_size_t()  
        if not kernel32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, size, ctypes.byref(n)):  
            return None  
        return bytes(buf[:n.value])  
  
    def u32(self, addr):  
        b = self.read(addr, 4); return struct.unpack('<I', b)[0] if b else None  
    def i32(self, addr):  
        b = self.read(addr, 4); return struct.unpack('<i', b)[0] if b else None  
    def f32(self, addr):  
        b = self.read(addr, 4); return struct.unpack('<f', b)[0] if b else None  
    def ptr(self, addr):  
        return self.u32(addr)  # 32-bit hra  
  
# ---------- známe adresy a offsety (z src/Launcher/LogLock.cs) ----------  
  
# funkčné kotvy (image base + offset)  
ADDR_PREDATOR_LOOP   = 2167008   # iteruje zvieratá: eax=zviera, [eax+0x10]=profil, [eax+0x14]=model  
ADDR_ANIMAL_STATE    = 2167040   # číta [eax+0x1288] → state objekt; 4=dead, 5=harvested  
ADDR_LOCAL_PLAYER    = 2167088   # [ecx+0x12C4] = network manager  
ADDR_NETMGR          = 2167104   # [ecx+0x12C4]; [ecx+0x10] = local player id  
ADDR_BEHAVIOUR       = 2167120   # [eax+0x12C8] = behaviour profil  
ADDR_RACK_BUILD      = 2308421   # species record +0x5B8 = generator, +0x5E8 = flag  
ADDR_SCORE_DRAW      = 2309996   # draw call po rack build  
  
# offsety v zázname zvieraťa (overené patchmi)  
OFF_SPECIES   = 0x04     # species record ptr  
OFF_PROFILE   = 0x10     # behaviour profil ptr  
OFF_MODEL     = 0x14     # model ptr  
OFF_STATE     = 0x1288   # state objekt ptr (state: 4=dead, 5=harvested)  
OFF_NETMGR    = 0x12C4   # network manager ptr  
OFF_BEHAVIOUR = 0x12C8   # behaviour profil ptr  
  
# offsety v network manageri  
OFF_LOCAL_PLAYER_ID = 0x10   # local player id  
OFF_PLAYER_POS      = 0x1C   # float x,y,z — OVERENÉ len na aute, nie na hráčovi!  
  
# species record  
OFF_SPECIES_GENERATOR = 0x5B8  
OFF_SPECIES_FLAG      = 0x5E8  
  
# ---------- TODO: doplníš z reverznej fázy ----------  
ENTITY_LIST_ROOT = None   # pointer chain na zoznam spawnutých zvierat — nájdi cez predator loop  
OFF_ANIMAL_POS   = None   # float x,y,z v zázname zvieraťa  
OFF_ANIMAL_SCORE = None   # seed/score  
OFF_ANIMAL_GENDER= None   # pohlavie  
OFF_STATE_VALUE  = 0x00   # offset čísla stavu v state objekte — overiť  
  
STATE_NAMES = {4: "dead", 5: "harvested"}  # ostatné doplníš pozorovaním  
  
# ---------- čítanie zvieraťa ----------  
  
def read_animal(mem, addr):  
    """Prečíta známe polia záznamu zvieraťa na adrese addr."""  
    a = {}  
    a['addr']     = addr  
    a['species']  = mem.ptr(addr + OFF_SPECIES)  
    a['profile']  = mem.ptr(addr + OFF_PROFILE)  
    a['model']    = mem.ptr(addr + OFF_MODEL)  
    state_obj     = mem.ptr(addr + OFF_STATE)  
    a['state_obj']= state_obj  
    a['state']    = mem.i32(state_obj + OFF_STATE_VALUE) if state_obj else None  
    a['netmgr']   = mem.ptr(addr + OFF_NETMGR)  
    a['behaviour']= mem.ptr(addr + OFF_BEHAVIOUR)  
    if OFF_ANIMAL_POS is not None:  
        a['pos'] = (mem.f32(addr + OFF_ANIMAL_POS),  
                    mem.f32(addr + OFF_ANIMAL_POS + 4),  
                    mem.f32(addr + OFF_ANIMAL_POS + 8))  
    if OFF_ANIMAL_SCORE is not None:  
        a['score'] = mem.f32(addr + OFF_ANIMAL_SCORE)  
    return a  
  
def player_pos(mem, animal_addr):  
    """Pozícia hráča cez network manager zvieraťa (offset overený na aute — over na hráčovi!)."""  
    nm = mem.ptr(animal_addr + OFF_NETMGR)  
    if not nm: return None  
    return (mem.f32(nm + OFF_PLAYER_POS),  
            mem.f32(nm + OFF_PLAYER_POS + 4),  
            mem.f32(nm + OFF_PLAYER_POS + 8))  
  
# ---------- režim 1: dump (reverzný nástroj) ----------  
  
def dump(mem, addr, size=0x1400):  
    """Hex dump záznamu — hľadaj tu pozície (3 floaty po sebe), score, pohlavie."""  
    data = mem.read(addr, size)  
    if not data:  
        print("čítanie zlyhalo"); return  
    for off in range(0, size, 16):  
        row = data[off:off+16]  
        hexs = ' '.join(f'{b:02X}' for b in row)  
        # interpretuj aj ako floaty — pozície a score sú floaty  
        fl = ''  
        if len(row) >= 12:  
            f = struct.unpack('<fff', row[:12])  
            if all(-20000 < v < 20000 and v == v for v in f):  # sane world coords  
                fl = f'  float: {f[0]:9.1f} {f[1]:9.1f} {f[2]:9.1f}'  
        print(f'+0x{off:04X}  {hexs:<48}{fl}')  
  
# ---------- režim 2: radar ----------  
  
def radar(mem):  
    if ENTITY_LIST_ROOT is None:  
        print("ENTITY_LIST_ROOT nie je známy — najprv nájdi pointer chain (pozri dump režim)")  
        print("Kotva: predator loop na 0x%X iteruje zvieratá" % (mem.base + ADDR_PREDATOR_LOOP))  
        return  
    while True:  
        # TODO: prejdi entity list cez ENTITY_LIST_ROOT  
        animals = []  # [(addr, ...), ...]  
        for addr in animals:  
            a = read_animal(mem, addr)  
            pp = player_pos(mem, addr)  
            dist = None  
            if pp and a.get('pos'):  
                dist = math.dist(pp, a['pos'])  
            print(f"0x{a['addr']:08X} species=0x{a['species'] or 0:X} "  
                  f"state={STATE_NAMES.get(a['state'], a['state'])} "  
                  f"pos={a.get('pos')} score={a.get('score')} dist={dist and round(dist,1)}")  
        time.sleep(0.5)  
  
# ---------- main ----------  
  
if __name__ == '__main__':  
    if len(sys.argv) > 1 and sys.argv[1] == '--exe':  
        check_exe(sys.argv[2]); sys.exit(0)  
    mem = Mem()  
    if len(sys.argv) > 1 and sys.argv[1] == 'dump':  
        dump(mem, int(sys.argv[2], 16), int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x1400)  
    else:  
        radar(mem)
