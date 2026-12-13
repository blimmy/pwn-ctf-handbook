# 00 — Quick triage: เปิดโจทย์มาแล้วทำอะไร

เป้าหมายของช่วงแรกไม่ใช่ “เขียน exploit ให้เร็วที่สุด” แต่คือทำแผนที่ว่า binary รับ input ทางไหน, มี mitigation อะไร และ bug ให้ primitive แบบใด

## 1. เก็บไฟล์ให้ครบ

โจทย์อาจให้ `binary`, `libc.so.6`, dynamic loader, source, Dockerfile หรือ host/port มา สิ่งเหล่านี้เปลี่ยนวิธีทำโจทย์ทั้งหมด

```bash
file ./chall
sha256sum ./chall libc.so.6 2>/dev/null
pwn checksec ./chall
ldd ./chall
readelf -hW ./chall
readelf -lW ./chall
readelf -dW ./chall
```

บันทึกอย่างน้อย:

- architecture และ bitness
- dynamically หรือ statically linked
- libc/loader ที่โจทย์ให้มา
- RELRO, Canary, NX, PIE
- stripped หรือมี symbols
- protocol: stdin, TCP, menu, binary packet

> ใช้ libc และ loader ของโจทย์เสมอ อย่าเดา offset จาก libc ในเครื่องตัวเอง

## 2. รันแบบผู้ใช้ก่อน

```bash
./chall
strace -f -o strace.log ./chall
ltrace -f -o ltrace.log ./chall
strings -a -n 4 ./chall | less
```

จด menu, prompt, ขนาดสูงสุด, index, command และลำดับ state ที่ทำได้ เช่น:

```text
create(index, size, data)
edit(index, data)
show(index)
delete(index)
```

แค่เห็น API แบบนี้ก็ควรทดสอบ `delete → show`, `delete → edit`, `delete → delete`, index ติดลบ และ size ขอบเขตทันที

## 3. ทดสอบอาการแบบเร็ว

| การทดลอง | ถ้าเกิดอาการนี้ | สงสัย |
|---|---|---|
| ส่ง `A` ยาวขึ้นเรื่อย ๆ | crash ที่ `ret` หรือ RIP มาจาก input | Stack overflow |
| ส่ง `%p.%p.%p` | มี pointer ถูกพิมพ์ | Format string |
| `delete(i)` แล้ว `show(i)` | อ่านข้อมูลเก่าหรือ crash | UAF |
| `delete(i)` สองครั้ง | allocator abort หรือ chunk ซ้ำ | Double free |
| ใช้ index `-1`, จำนวนมาก | อ่าน/เขียน object อื่น | OOB |
| size `-1`, `0xffffffff`, ค่าคูณใหญ่ | allocation/copy ขนาดผิด | Integer bug |
| เขียนพอดีขนาด + 1 | metadata/pointer เปลี่ยน 1 byte | Off-by-one |
| รันหลาย thread แล้วผลเปลี่ยน | ผ่าน check บางครั้ง | Race/TOCTOU |

## 4. แปลง crash เป็น primitive

ถามต่อว่า “เราคุมอะไรได้”:

| Primitive | หลักฐานที่ต้องหา | ใช้ทำอะไรต่อ |
|---|---|---|
| Address leak | pointer stack/heap/PIE/libc หลุด | คำนวณ base, แก้ ASLR |
| Arbitrary read | เลือก address แล้วอ่านได้ | leak GOT, stack, libc |
| Arbitrary write | เลือก address/value แล้วเขียนได้ | ทับ GOT, callback, return address |
| Control RIP/PC | instruction pointer มาจาก payload | ret2win, ROP, SROP |
| Heap overlap | สอง handle ชี้ allocation เดียวกัน | แก้ object/metadata ผ่านอีก handle |
| Controlled allocation | `malloc` คืน address ที่เลือก | ทับ target object/pointer |

Crash อย่างเดียวไม่พอ ต้องพิสูจน์ primitive ให้ได้ก่อนเลือกเทคนิค

## 5. อ่าน mitigation แล้วเลือกเส้นทาง

| สถานการณ์ | เส้นทางเริ่มต้น |
|---|---|
| มี `win()` + No PIE + คุม RIP | ret2win |
| NX ปิด + คุม RIP + มี address | ret2shellcode |
| NX เปิด + leak libc ได้ | ret2libc / ROP |
| PIE เปิด | leak code pointer ก่อนคำนวณ PIE base |
| Canary เปิด | leak canary หรือเลี่ยง stack overwrite |
| Partial RELRO + arbitrary write | GOT overwrite |
| Full RELRO | function pointer, stack, FSOP หรือ data-only |
| Seccomp ห้าม `execve` | ORW: `open/read/write` เพื่ออ่าน flag |
| UAF object มี callback/vtable | reclaim size เดิมแล้วทับ pointer |
| Tcache + safe-linking | ต้องรู้ chunk/heap address ก่อน poison pointer |

## 6. กติกาเรื่อง base address

คำนวณแบบเดียวกันทุก region:

```python
pie_base  = leaked_code_ptr - known_code_offset
libc_base = leaked_libc_ptr - libc.symbols['known_symbol']
heap_base = leaked_heap_ptr & ~0xfff
```

ตรวจ sanity:

- base มัก page-aligned ลงท้าย `000`
- pointer code อยู่ใน executable mapping
- pointer heap อยู่ใน heap mapping
- อย่าฮาร์ดโค้ด address จาก GDB หาก ASLR ยังทำงาน

## 7. Definition of done

- อธิบาย root cause ได้หนึ่งประโยค
- trigger ซ้ำได้อย่างน้อย 9/10 ครั้ง
- รู้ primitive ที่ได้จริง
- ทุก base มาจาก leak ไม่ใช่เดา
- local และ remote ใช้ protocol เดียวกัน
- script ตรวจพบ `WTCTT2026{...}` และหยุดอย่างชัดเจน
- จด libc, loader, architecture และ mitigation ไว้ใน writeup
