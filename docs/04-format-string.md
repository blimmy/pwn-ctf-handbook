# 04 — Format String

## Root cause

```c
printf(user_input);          // vulnerable
printf("%s", user_input);   // correct
```

ผู้เล่นควบคุม format specifier จึงอาจอ่าน argument ด้วย `%p/%s` และเขียนจำนวน byte ที่พิมพ์แล้วด้วย `%n`

## ยืนยันช่องโหว่

```text
AAAA.%p.%p.%p.%p.%p.%p
```

ถ้าเห็น `0x41414141...` หรือ pointer จำนวนมาก แปลว่า format string ถูก interpret

## หา argument offset

```python
for i in range(1, 50):
    # สร้าง connection ใหม่ต่อรอบหาก program รับ input ครั้งเดียว
    payload = f'AAAABBBB%{i}$p'.encode()
```

หรือใช้ `FmtStr` เมื่อ oracle มี behavior คงที่:

```python
def exec_fmt(payload):
    p = process('./chall')
    p.sendline(payload)
    return p.recvall()

offset = FmtStr(exec_fmt).offset
```

## Primitive 1: leak

| Specifier | ผล |
|---|---|
| `%p` | pointer/value แบบ hex |
| `%<n>$p` | argument ตำแหน่งที่ n |
| `%s` | dereference pointer แล้วพิมพ์ string |
| `%<n>$s` | dereference argument ที่ n |

หา pointer ที่ stable แล้วจัดประเภทจากช่วง address และ mapping อย่าหัก offset แบบเดาสุ่ม

## Primitive 2: write

| Specifier | ขนาดเขียนทั่วไป |
|---|---:|
| `%n` | 4 bytes |
| `%hn` | 2 bytes |
| `%hhn` | 1 byte |
| `%ln` / `%lln` | 8 bytes ตาม ABI |

ใช้ pwntools ลดข้อผิดพลาดเรื่อง ordering และ wrap-around:

```python
payload = fmtstr_payload(
    offset,
    {target_address: desired_value},
    write_size='short',
)
```

## เลือก target

### Partial/No RELRO

GOT ยังเขียนได้ จึงอาจเปลี่ยน function ที่จะถูกเรียกภายหลังไปยัง `win()` หรือ target ที่เหมาะสม

### Full RELRO

GOT read-only ให้มองหา:

- function pointer/callback ใน `.data`, `.bss` หรือ heap
- exit handler หรือ application-specific dispatch table
- saved return address เมื่อรู้ stack address
- data-only target เช่น permission flag

target ต้องสอดคล้องกับ signature และ control-flow protection ไม่ใช่ pointer ทุกจุดจะเรียก address ใดก็ได้

## Null-byte และ alignment บน amd64

address มักมี `\x00` จึงวาง address ท้าย format string และจัดให้ตรง 8-byte boundary โดย `fmtstr_payload` ช่วยเรื่องนี้ได้

## ปัญหาที่พบบ่อย

- offset เปลี่ยนเพราะ prepend menu text หรือเปลี่ยนความยาว payload
- program sanitize `%n` แต่ยัง leak ด้วย `%p/%s` ได้
- output จำนวนมากทำให้ connection timeout
- Full RELRO ทำให้เขียน GOT ไม่ได้
- payload เขียนหลาย halfword แล้ว count wrap ผิด
- remote libc ต่างจาก local ทำให้ target address ผิด

## แนวแก้โค้ด

```c
printf("%s", user_input);
snprintf(dst, sizeof(dst), "%s", user_input);
```

เปิด `-Wformat -Wformat-security -Werror=format-security` และห้าม user-controlled string เป็น format argument
