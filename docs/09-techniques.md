# 09 — เทคนิค exploit และเวลาที่ควรใช้

รายการนี้คือ **technique** ไม่ใช่ชนิดช่องโหว่

| Technique | ต้องมีอะไร | ใช้เมื่อ | ข้อควรระวัง |
|---|---|---|---|
| ret2win | RIP control + address `win` | binary มีฟังก์ชันชนะ | PIE/alignment |
| ret2shellcode | RIP control + executable memory | NX ปิด | address/bad chars |
| ret2libc | RIP control + libc base | NX เปิด | libc ต้องตรง remote |
| ROP | RIP control + gadgets | ต้องเรียกหลาย function/syscall | alignment/side effects |
| Stack pivot | RIP control + writable large region | stack chain สั้นเกิน | fake stack layout |
| SROP | `syscall` + set RAX=15 + fake frame | gadget น้อย, ต้อง set หลาย register | kernel/arch/frame layout |
| ret2dlresolve | dynamic linker path + writable memory | ไม่มี libc leak | linker/version/RELRO constraints |
| GOT overwrite | arbitrary write + writable GOT | No/Partial RELRO | ต้องมี trigger หลัง write |
| Tcache poisoning | freed chunk write + heap knowledge | ต้องการ controlled allocation | glibc version/safe-linking |
| Fastbin dup | double free + size/bin control | tcache ถูกเติมหรือไม่มี | allocator checks |
| FSOP | FILE corruption + libc knowledge | Full RELRO/heap primitive | version-specific มาก |
| Vtable hijack | object/vptr control | C++ UAF/type confusion | CFI/IBT/signature |
| ORW | syscall/function calls | seccomp ห้าม shell | path/fd/syscall allowlist |
| Data-only | write ไป field สำคัญ | control-flow protection สูง | ต้องเข้าใจ invariant |

## การเลือกแบบประหยัดที่สุด

เลือก primitive ที่สั้นและ reliable ที่สุด:

```text
มี win()                 → ret2win ก่อน ROP ยาว
มี callback ใน object    → ทับ callback ก่อน allocator metadata
มี is_admin              → data-only ก่อนยึด RIP
Partial RELRO            → GOT อาจง่ายกว่า FSOP
มี syscall ORW ครบ       → อ่าน flag โดยไม่ต้อง shell
```

## Leak → Compute → Use

template ที่ใช้ซ้ำได้มากที่สุด:

```python
leak = receive_pointer()
base = leak - known_offset
assert base & 0xfff == 0
target = base + target_offset
use_target(target)
```

อย่า mix offset จากคนละ libc build และอย่าลืมว่า leak อาจชี้กลาง function/return site ไม่ใช่ต้น symbol

## ORW สำหรับ flag

เมื่อ seccomp ไม่ให้ `execve`, เป้าหมายจริงคือ output ที่ตรง regex:

```regex
WTCTT2026\{[^}\r\n]+\}
```

chain เชิงแนวคิด:

```text
fd = open/openat("flag")
n  = read(fd, writable_buffer, 0x100)
write(stdout, writable_buffer, n)
```

ชื่อไฟล์อาจเป็น `flag`, `flag.txt`, path ที่ให้มา หรืออยู่ใน argv/environment ต้องสำรวจก่อน hardcode

## Reliability checklist

- synchronize ด้วย prompt ไม่ใช้ `sleep()` หากหลีกเลี่ยงได้
- parse leak ตาม delimiter ที่แน่นอน
- validate base alignment/range
- สร้าง chain หลังตั้ง `elf.address`/`libc.address`
- แยก local, GDB และ remote transport
- ตั้ง timeout และแสดง raw output เมื่อ parse ล้ม
- ทดสอบหลายรอบและรายงาน success rate
