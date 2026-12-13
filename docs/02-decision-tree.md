# 02 — Decision tree: ถ้าเจอแบบนี้ ไปทางไหน

## ทางเข้าหลัก

```text
เริ่ม
├─ input ยาวแล้ว crash?
│  ├─ RIP/return address มาจาก input → Stack overflow
│  └─ heap metadata/object พัง → Heap overflow / OOB
├─ ใส่ %p แล้ว pointer หลุด? → Format string
├─ มี menu create/edit/show/delete?
│  ├─ delete → show/edit/use ได้ → UAF
│  ├─ delete ซ้ำได้ → Double free
│  └─ index ติดลบ/เกินได้ → OOB
├─ size/count ผ่านการคูณ บวก หรือ cast? → Integer bug
├─ object มี type tag / callback / vtable? → Type confusion/UAF target
└─ ผลขึ้นกับ timing/state? → Race/Logic bug
```

## เมื่อได้ primitive แล้ว

```text
มี address leak?
├─ code pointer → หา PIE base
├─ libc pointer → หา libc base
├─ heap pointer → หา heap base / safe-linking key
└─ stack pointer → หา return address / ROP storage

มี arbitrary write?
├─ Partial RELRO → พิจารณา GOT
├─ object มี callback/vtable → ทับ function pointer
├─ รู้ stack address → ทับ saved RIP / วาง ROP
├─ data สำคัญ → data-only attack
└─ Full RELRO + ไม่มี pointer ง่าย → พิจารณา FSOP/allocator target

คุม RIP?
├─ มี win() → ret2win
├─ NX ปิด → shellcode
├─ libc leak → ret2libc/ROP
├─ gadget น้อย + syscall → SROP
└─ ไม่มี libc leak + dynamic binary → ret2dlresolve (ตามเงื่อนไข)
```

## Stack overflow decision

```text
Canary?
├─ ไม่มี → หา offset ด้วย cyclic
└─ มี
   ├─ leak ได้ → leak canary แล้วใส่กลับ
   └─ leak ไม่ได้ → หาทางอื่น เช่น partial overwrite, logic, heap

PIE?
├─ ไม่มี → ใช้ symbol/gadget address ตรง
└─ มี → ต้อง leak code pointer หรือ partial overwrite

NX?
├─ ปิด → ret2shellcode เป็นตัวเลือก
└─ เปิด → code reuse: ret2win, ret2libc, ROP, SROP
```

## Heap decision

```text
รู้ glibc version ก่อนเสมอ

มี UAF?
├─ object มี callback/vtable → reclaim same-size object แล้วทับ pointer
└─ freed chunk เขียนได้ → tcache/fastbin poisoning ตาม version

มี double free?
├─ tcache era → duplicate allocation / Botcake ตามเงื่อนไข
└─ fastbin → fastbin dup ตามขนาดและ checks

มี heap overflow?
├─ object ข้างเคียงมี pointer → ทับ pointer โดยตรง
├─ ทับ size ได้ → overlap/consolidation
└─ ทับ freelist pointer ได้ → controlled allocation

safe-linking เปิด?
├─ มี heap/chunk leak → encode pointer = target ^ (chunk >> 12)
└─ ไม่มี leak → ต้องสร้าง leak หรือใช้เทคนิคที่ไม่ต้อง poison pointer
```

## Seccomp decision

อย่ารีบ spawn shell หาก `execve` ถูกห้าม

```text
อ่าน seccomp policy
├─ open/openat + read + write ใช้ได้ → ORW อ่าน flag
├─ มี fd ของ flag อยู่แล้ว → read/write จาก fd
├─ มี sendfile → ส่ง flag ออกโดยตรง
└─ syscall จำกัดมาก → ใช้ function ที่ import แล้วหรือ SROP ตาม allowlist
```

## จุดหยุดเพื่อทบทวน

ถ้า exploit ไม่เดิน ให้ถามตามลำดับ:

1. bug ถูกประเภทหรือไม่
2. primitive พิสูจน์แล้วหรือยัง
3. leak parse ถูก byte order และครบ 8 bytes หรือไม่
4. base page-aligned หรือไม่
5. libc/loader ตรงกับ remote หรือไม่
6. stack alignment ถูกหรือไม่
7. allocator version ตรงกับเทคนิคหรือไม่
8. prompt synchronization กิน output ผิดบรรทัดหรือไม่
