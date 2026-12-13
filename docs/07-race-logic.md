# 07 — Race, TOCTOU, Logic และ Data-only

## Race condition

Race ไม่ได้แปลว่า “ใส่ sleep แล้วลองใหม่” เสมอ ต้องหา invariant ที่ถูกแบ่งเป็นหลาย operation

```c
if (balance >= amount) {       // check
    // another thread acts here
    balance -= amount;         // use
}
```

หรือ double-fetch:

```c
if (req->len <= MAX) {
    copy(dst, req->data, req->len);   // อ่าน len อีกรอบ
}
```

### Workflow

1. ระบุ shared state
2. ระบุ check และ use ที่ต้องเห็นค่าคนละชุด
3. ขยาย window ด้วย load, scheduling, page fault หรือ repeated workers
4. เขียน harness วัด success rate
5. pin CPU/ปรับจำนวน thread เมื่อจำเป็น
6. แยก crash จาก success condition ให้ชัด

## TOCTOU บนไฟล์

```text
lstat(path) → validate → open(path)
```

path อาจชี้คนละ object ระหว่าง check กับ open แนวแก้ที่ถูกต้องคือเปิด handle ก่อนแล้ว validate/use object เดียวกัน เช่น `openat` พร้อม flag ที่เหมาะสมและ `fstat` บน fd

## Logic bug

ตัวอย่าง CTF:

- เรียก `claim_reward` ซ้ำเพราะ state ไม่ถูก commit
- ใช้ negative amount เพิ่ม balance
- edit object ก่อน create หรือหลัง delete
- authentication check อยู่เฉพาะบาง command
- length field กับ actual payload ไม่สอดคล้อง

คำถามหลักคือ “invariant ที่โปรแกรมตั้งใจรักษาคืออะไร และลำดับไหนทำให้มันพัง”

## Data-only attack

ไม่จำเป็นต้องคุม RIP:

```c
struct User {
    char name[32];
    int is_admin;
};
```

overflow 32 bytes แล้วตั้ง `is_admin = 1` อาจจบโจทย์ได้ แม้ NX, Canary, PIE, RELRO และ CFI เปิดทั้งหมด

target ที่ควรมองหา:

- `is_admin`, `authenticated`, `role`, `permission`
- balance, count, quota
- length/capacity ที่ช่วยขยาย primitive
- file descriptor หรือ path pointer
- state enum ที่ปลดล็อก command

## Reliability

สำหรับ race ให้รายงาน success rate ไม่ใช่เพียง “เคยผ่านหนึ่งครั้ง”:

```text
attempts: 1,000
success: 742
rate: 74.2%
median time: 1.8 s
```

แยก retry ที่ปลอดภัยออกจาก state ที่ทำให้ service เสียหาย และ reset target ระหว่างรอบตามกติกา CTF

## แนวแก้โค้ด

- ครอบ check+update ด้วย lock/transaction เดียวกัน
- copy user-controlled shared data เข้ามาครั้งเดียวแล้วใช้ snapshot
- operate ผ่าน handle เดียวแทน resolve path ซ้ำ
- enforce state transition ที่ server ไม่เชื่อ client
- validate business invariant หลัง parse และก่อน commit
