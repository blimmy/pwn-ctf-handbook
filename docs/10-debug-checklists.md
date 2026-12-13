# 10 — Debug checklist

## Exploit crash ก่อน gadget แรก

- offset ถูกหรือไม่
- input ถูกตัดที่ null/newline/space หรือไม่
- `send()` กับ `sendline()` ต่างกันหรือไม่
- address pack ถูก bitness/endian หรือไม่
- PIE base ถูกหรือยัง
- canary ถูกทับหรือไม่

## เข้า gadget แรกแล้ว crash

- stack layout มีค่าให้ทุก `pop` หรือไม่
- gadget มี side effect เช่น `pop r15` เพิ่มหรือไม่
- stack alignment 16-byte ก่อน call ถูกหรือไม่
- target page executable หรือไม่
- function signature/arguments ตรง ABI หรือไม่

## Leak ดูผิด

- อ่าน output ผิดบรรทัดหรือ prompt ค้างหรือไม่
- `puts` หยุดที่ null byte จึงต้อง `ljust(8, b'\0')`
- leak เป็น pointer ของ symbol ไหน + offset เท่าไร
- base ลงท้าย `000` หรือไม่
- local/remote libc เป็น build เดียวกันหรือไม่

## Heap exploit ไม่คืน target

- request size อยู่ size class เดียวกันหรือไม่
- tcache count และ order ตรงที่คิดหรือไม่
- chunk ถูก consolidate ไป bin อื่นหรือไม่
- target 0x10-aligned หรือไม่
- safe-linking ใช้ address ของ chunk ที่เก็บ next pointer ถูกตัวหรือไม่
- malloc/free เพิ่มเติมจาก I/O library เปลี่ยน heap หรือไม่

## Works local, fails remote

- libc/loader ต่างกัน
- newline/protocol ต่างกัน
- remote เป็น fork server และ state ต่างกัน
- timeout สั้นเกิน
- ASLR ถูกปิดเฉพาะ local
- environment/argv ทำ stack layout ต่างกัน
- challenge ใช้ container architecture ต่างจาก host

## วิธีเก็บหลักฐาน

```bash
ulimit -c unlimited
./chall < payload.bin
gdb -q ./chall core
```

```text
pwndbg> checksec
pwndbg> vmmap
pwndbg> context
pwndbg> telescope $rsp 30
pwndbg> x/10i $rip
pwndbg> bt
```

บันทึก:

- command ที่ reproduce
- payload hash/hex
- registers ที่ crash
- stack/heap snapshot
- mapping และ base address
- libc/loader build ID

## Checklist ก่อนส่ง flag

- output มี `WTCTT2026{...}` ครบทั้งวงเล็บ
- ไม่มี terminal escape หรือ byte แปลกปนใน flag
- rerun จาก clean process/container แล้วได้ซ้ำ
- script ไม่พึ่ง GDB-only API เช่น `p.libs()` ใน remote mode
- writeup อธิบาย root cause → primitive → technique ได้
