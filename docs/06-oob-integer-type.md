# 06 — OOB, Integer Bug และ Type Confusion

## Out-of-Bounds (OOB)

### Pattern

```c
Item *get(int index) {
    return items[index];       // ไม่มี bounds check
}
```

ตรวจทั้งสองด้าน:

```c
if (index < 0 || index >= item_count) reject();
```

แค่เช็ก `index < item_count` แต่ลืม `index >= 0` อาจเปิด negative index โดยเฉพาะเมื่อ pointer arithmetic เกิดก่อน cast

### OOB Read

ใช้เพื่อหา:

- PIE pointer
- libc/GOT pointer
- heap pointer
- stack pointer/canary
- object layout

ทำแผนที่ index → address ก่อน อย่าสุ่มจน crash:

```text
address(index) = base + index * element_size
```

### OOB Write

target ตามลำดับ:

1. data flag หรือ length เพื่อขยาย primitive
2. object pointer เพื่อให้ read/write ไป address ที่เลือก
3. callback/vtable
4. allocator metadata

## Off-by-one / Off-by-null

### Pattern

```c
for (i = 0; i <= size; i++)  // ควรเป็น i < size
    dst[i] = src[i];
```

หนึ่ง byte อาจเปลี่ยน:

- LSB ของ pointer เพื่อ partial overwrite
- null terminator ของ string
- heap chunk size/PREV_INUSE
- saved frame pointer เพื่อ stack pivot

ข้อดีของ partial pointer overwriteคือ upper bytes อาจยังถูกต้องแม้ ASLR เปิด แต่ต้องคำนวณ page/entropy และ byte ที่ input เขียนได้จริง

## Integer overflow / underflow

### Allocation math

```c
uint32_t bytes = count * element_size;
void *p = malloc(bytes);
read(fd, p, (size_t)count * element_size);
```

ถ้าคูณครั้งแรก overflow ใน 32-bit แต่ครั้งหลังขยายเป็น 64-bit จะเกิด allocation เล็กและ copy ใหญ่

ตรวจด้วยสมการ modular arithmetic:

```text
(count * element_size) mod 2^width = allocated_size
```

### Signedness

```c
int len = read_len();
if (len < 0x100) {
    read(fd, buf, len);       // len ถูก cast เป็น size_t
}
```

`-1 < 0x100` เป็นจริง แต่เมื่อ cast เป็น unsigned อาจกลายเป็นค่ามหาศาล

### Truncation

```c
uint16_t short_len = user_controlled_u32;
malloc(short_len);
memcpy(dst, src, user_controlled_u32);
```

ทดสอบ boundary สำคัญ: `-1`, `0`, `1`, `MAX-1`, `MAX`, `MAX+1`, high bit และค่าที่ทำให้ผลคูณข้าม width

## Type confusion

### Pattern

```c
if (obj->type == ADMIN) {
    Admin *a = (Admin *)obj;
    a->callback();
}
```

ถ้าแก้ `type` ได้หรือ allocator reuse object ต่างชนิดใน slot เดิม field ธรรมดาอาจถูกตีความเป็น pointer

### C++ vtable

```text
object + 0x00: vptr  ──> vtable[0], vtable[1], ...
object + 0x08: fields
```

เส้นทางทั่วไป:

```text
UAF/type confusion → คุม vptr → ชี้ legitimate/fake vtable → virtual call
```

เมื่อ CFI/IBT เปิด อาจต้องชี้ไปยัง function ที่เป็น valid indirect-call target และ signature เหมาะสม ไม่ใช่ address ใดก็ได้

## Uninitialized memory

### Pattern

```c
struct Reply r;              // ไม่ zero-init
r.status = 1;
write(fd, &r, sizeof(r));    // padding/field อื่นรั่วออกไป
```

อาจ leak pointer, stack data หรือ canary โดยไม่ต้องเกิด memory corruption

แนวตรวจ:

- เรียก path เดิมหลายครั้งแล้วเทียบ bytes
- เปลี่ยน stack/heap grooming ก่อนรับ output
- ใช้ MemorySanitizer/Valgrind หากมี source

## แนวแก้โค้ด

```c
if (count > SIZE_MAX / element_size) reject();
bytes = count * element_size;

if (offset > buffer_len || length > buffer_len - offset) reject();

struct Reply r = {0};
```

- ใช้ type เดียวกันตลอดเส้นทาง size calculation
- ตรวจ overflow ก่อนบวก/คูณ ไม่ใช่หลัง overflow แล้ว
- validate type tag กับ allocation type จริง
- เปิด UBSan/ASan/MSan ใน test/fuzz build
