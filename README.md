# PWN CTF Handbook (ภาษาไทย)

คู่มือวิเคราะห์โจทย์ pwn แบบ **เห็นอาการ → ระบุ bug → สร้าง primitive → เลือกเทคนิค → รับมือ mitigation** สำหรับ CTF และแล็บที่ได้รับอนุญาต

> ไม่มี exploit ที่ใช้ได้กับทุก binary แต่มี workflow ที่ใช้ซ้ำได้ คู่มือนี้จึงเน้นการตัดสินใจและเหตุผล มากกว่าการจำ payload

![PWNABLE CTF Roadmap](assets/pwnable-ctf-roadmap.png)

## เริ่มตรงไหน

1. อ่าน [Quick triage: เปิดไฟล์มาแล้วทำอะไร](docs/00-quick-triage.md)
2. ใช้ [Decision tree: ถ้าเจอแบบนี้ ไปทางไหน](docs/02-decision-tree.md)
3. เปิดหมวดช่องโหว่ที่ตรงกับอาการ
4. ตรวจ [Mitigation matrix](docs/08-mitigations.md) ก่อนเลือก payload
5. ใช้ [Exploit template](templates/exploit.py) เป็นโครง ไม่ใช่คำตอบสำเร็จรูป

## มีกี่ประเภท

ถ้านับตาม **root cause** ที่พบบ่อยใน Linux userland pwn จะจัดได้ประมาณ **12 กลุ่มหลัก**:

| # | กลุ่มช่องโหว่ | อาการเด่น | ผลที่มักต้องการ |
|---:|---|---|---|
| 1 | Stack Buffer Overflow | input ยาวแล้ว crash ใกล้ `ret` | คุม RIP, ROP |
| 2 | Heap Buffer Overflow | เขียนล้น allocation ไป object ข้างเคียง | ทับ pointer/metadata |
| 3 | Out-of-Bounds Read/Write | index ติดลบหรือเกินจำนวนสมาชิก | leak / arbitrary R/W |
| 4 | Off-by-one / Off-by-null | เขียนเกิน 1 byte | เปลี่ยน size/pointer บางส่วน |
| 5 | Use-After-Free (UAF) | `delete` แล้ว `show/edit/use` ได้ | reclaim object, function pointer |
| 6 | Double Free / Invalid Free | ลบ index เดิมซ้ำหรือ free pointer แปลก | chunk overlap / allocator control |
| 7 | Format String | `%p` แสดง address, `%n` เขียนค่า | leak / arbitrary write |
| 8 | Integer Bug | overflow, truncation, signedness | allocation เล็กแต่ copy ใหญ่ |
| 9 | Type Confusion / Vtable | object ถูกตีความเป็นอีกชนิด | fake object/vtable |
| 10 | Uninitialized Memory | output มีข้อมูลเก่าหรือ pointer หลุด | info leak |
| 11 | Race Condition / TOCTOU | ผลเปลี่ยนตาม timing/thread | state bypass / memory corruption |
| 12 | Logic / Data-only Bug | แก้ flag, role, length โดยไม่คุม RIP | auth/permission bypass |

ถ้าแยก subtype เช่น stack/heap OOB, signed/unsigned, fastbin/tcache, vtable/JIT และ kernel race จำนวนจะเกิน 20–30 แบบได้ จึงไม่ควรจำเป็นเลขตายตัว

## อย่าสับสน 3 ชั้นนี้

```text
BUG                     PRIMITIVE                    EXPLOIT TECHNIQUE
Use-After-Free    ->    Heap overlap / write    ->   Tcache poisoning
Stack overflow    ->    Control RIP             ->   ret2libc / ROP
Format string     ->    Leak + arbitrary write  ->   GOT overwrite
OOB read          ->    Address leak            ->   คำนวณ PIE/libc base
```

- **Bug** คือสาเหตุ เช่น UAF, overflow, format string
- **Primitive** คือความสามารถที่สร้างได้ เช่น leak, arbitrary read/write, control RIP
- **Technique** คือวิธีใช้ primitive เช่น ROP, SROP, tcache poisoning, FSOP

## เนื้อหา

- [00 — Quick triage](docs/00-quick-triage.md)
- [01 — Catalog ช่องโหว่และอาการ](docs/01-vulnerability-catalog.md)
- [02 — Decision tree](docs/02-decision-tree.md)
- [03 — Stack exploitation](docs/03-stack.md)
- [04 — Format string](docs/04-format-string.md)
- [05 — Heap, UAF และ Double Free](docs/05-heap.md)
- [06 — OOB, Integer, Type Confusion](docs/06-oob-integer-type.md)
- [07 — Race, Logic และ Data-only](docs/07-race-logic.md)
- [08 — Mitigations](docs/08-mitigations.md)
- [09 — เทคนิค exploit และเวลาที่ควรใช้](docs/09-techniques.md)
- [10 — Debug checklist](docs/10-debug-checklists.md)
- [pwndbg/GDB cheatsheet](cheatsheets/gdb-pwndbg.md)

## Flag format

ค่าเริ่มต้นของ helper และ template ใน repo นี้คือ:

```text
WTCTT2026{...}
```

ค้นหา flag จากไฟล์หรือ stdout ได้ด้วย:

```bash
python3 tools/extract_flag.py output.txt
some_exploit | python3 tools/extract_flag.py
```

## ขอบเขต

ใช้กับโจทย์ CTF, wargame และระบบที่คุณมีสิทธิ์ทดสอบเท่านั้น ตัวอย่างตั้งใจสอนการวิเคราะห์และไม่มี target จริงหรือ credential ใด ๆ
