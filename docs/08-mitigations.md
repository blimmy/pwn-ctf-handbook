# 08 — Mitigation matrix

Mitigation ไม่ได้บอกว่า “exploit ไม่ได้” แต่บอกว่า primitive เดิมยังขาดอะไร

| Mitigation | ป้องกันอะไร | สิ่งที่ต้องหาเพิ่ม | สิ่งที่ไม่ควรทำ |
|---|---|---|---|
| NX/DEP | รัน code ใน stack/heap | code reuse: ROP/SROP/ret2libc | กระโดดเข้า shellcode ตรง ๆ |
| ASLR | เดา address mapping | info leak หรือ partial overwrite | hardcode local address |
| PIE | สุ่ม base ของ main binary | leak code pointer | ใช้ `elf.symbols` เป็น absolute โดยไม่ rebase |
| Stack Canary | overwrite ก่อน return | leak canary หรือเลี่ยง stack | ส่ง padding ทับ canary แบบเดา |
| Partial RELRO | GOT บางส่วนยังเขียนได้ | arbitrary write + trigger | — |
| Full RELRO | GOT read-only | callback, stack, data-only, FSOP | เขียน GOT |
| Safe-Linking | encode tcache/fastbin pointer | heap/chunk leak + alignment | เขียน raw target ลง fd |
| Seccomp | จำกัด syscall | ORW หรือ syscall ที่ allow | spawn shell โดยไม่อ่าน policy |
| CFI/IBT/CET | จำกัด control-flow target/return | valid target, data-only, syscall path | สมมติ function pointer ใดก็เรียกได้ |
| Fortify | เพิ่ม bounds/format checks | bug/path อื่น | พึ่ง unsafe libc call แบบเดิม |

## checksec interpretation

```bash
pwn checksec ./chall
```

ตัวอย่าง reasoning:

```text
Full RELRO + Canary + NX + PIE
```

ไม่ได้แปลว่าโจทย์ตัน แต่แปลว่า:

- GOT overwrite ไม่ใช่เส้นทางตรง
- stack overflow ต้อง leak/รักษา canary
- shellcode บน stack ไม่ทำงาน
- address binary ต้องมาจาก leak

ดังนั้น UAF ไปทับ application callback หรือ data-only bug อาจง่ายกว่า stack chain มาก

## ASLR leaks ที่พบบ่อย

| ต้องการ base | ตัวอย่าง leak |
|---|---|
| PIE | address ของ `main`, function pointer, return address |
| libc | GOT content, `_IO_2_1_stdout_`, unsorted-bin pointer |
| heap | object address, freed chunk pointer |
| stack | local buffer, `environ`, format-string stack pointer |

## RELRO

- **No RELRO**: GOT writable
- **Partial RELRO**: `.got.plt` มักยัง writable และใช้ lazy binding
- **Full RELRO**: resolve ตอนเริ่มและ mark GOT read-only

ตรวจ target write ใน debugger จริง อย่าอาศัยชื่อ mitigation อย่างเดียว

## Seccomp

ดู policy ด้วยเครื่องมือเช่น `seccomp-tools dump ./chall` ใน Linux lab แล้ววาง syscall chain ตาม allowlist

CTF มักต้องการอ่าน flag จึงพบบ่อย:

```text
openat(AT_FDCWD, "flag", O_RDONLY)
read(fd, buf, n)
write(1, buf, n)
```

## Allocator version

คำว่า “tcache มี” ยังไม่พอ ต้องรู้การเปลี่ยนแปลงสำคัญ:

- glibc 2.26+: tcache
- glibc 2.29+: tcache double-free checks แข็งขึ้น
- glibc 2.32+: safe-linking
- glibc 2.34+: malloc/free hooks ไม่ใช่ target ปกติแล้ว

ตรวจ source/How2Heap branch ที่ตรง version ทุกครั้ง
