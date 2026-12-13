# 05 — Heap, UAF และ Double Free

Heap pwn ต้องรู้ allocator และ version ก่อน เพราะเทคนิคเดียวกันอาจใช้ได้ใน glibc 2.31 แต่ล้มใน 2.39

```bash
ldd --version
strings ./libc.so.6 | grep -m1 'GNU C Library'
```

## Mental model ของ glibc chunk

บน amd64 pointer ที่ `malloc()` คืนมามักอยู่หลัง metadata 0x10 bytes:

```text
[prev_size][size|flags][user data................]
                       ^ malloc() return value
```

free chunk จะนำช่วง user data ไปเก็บ freelist pointer ตาม bin ที่เกี่ยวข้อง

## UAF

### Code smell

```c
free(notes[i]);
// notes[i] ไม่ถูก set เป็น NULL
...
notes[i]->callback();
```

### แนวทำโจทย์ที่ง่ายที่สุด

1. allocate object เป้าหมาย
2. free แต่เก็บ dangling pointer
3. allocate object ชนิดอื่นที่ size class เดียวกัน
4. ใส่ข้อมูลควบคุม callback/vtable/length
5. trigger การใช้ pointer เก่า

```text
Object: [name: 32][callback: 8]
Spray : [AAAA... 32][address of win]
```

ก่อนใช้ tcache poisoning ให้ถามก่อนว่า reclaim same-size object แล้วทับ function pointer โดยตรงได้หรือไม่ วิธีตรงมัก reliable กว่า

## Double Free

```c
free(p);
free(p);   // หรือผ่าน handle สองตัวที่ alias กัน
```

เป้าหมายทั่วไปคือทำให้ allocation เดียวถูกคืนสองครั้ง เกิดสอง handle ชี้ memory เดียวกัน หรือควบคุม freelist

modern glibc ตรวจ double free ใน tcache จึงอาจต้อง:

- ทำให้ chunk ออกจาก tcache ก่อน free ซ้ำ
- ใช้ consolidation/overlap เช่นแนวคิด House of Botcake
- ใช้ aliasing ที่ allocator มองไม่เห็นว่าเป็น entry เดิม

เทคนิคขึ้นกับ version และ heap state ห้ามย้าย payload จาก writeup อื่นมาใช้โดยไม่ตรวจ source ของ allocator รุ่นเป้าหมาย

## Heap overflow

หา object ข้างเคียงที่มี field มีค่า:

```text
[attacker buffer][target size][target data][callback]
        overflow ------------------------->
```

ลำดับความง่ายของ target:

1. application function pointer / vtable
2. length/index/pointer field เพื่อสร้าง arbitrary R/W
3. chunk size เพื่อสร้าง overlap
4. allocator freelist pointer เพื่อ controlled allocation

## Tcache poisoning และ safe-linking

glibc รุ่นที่มี safe-linking เก็บ next pointer แบบ encode โดยแนวคิดทั่วไปคือ:

```python
encoded_next = target ^ (chunk_address >> 12)
```

ดังนั้นต้องรู้ address ของ chunk ที่เก็บ pointer และ target ต้องผ่าน alignment/check ของ allocator

workflow:

```text
free A, free B
tcache: B -> A
corrupt B.next = encoded(target)
malloc → B
malloc → target
```

ผลที่ต้องพิสูจน์คือ `malloc(size)` คืน address ที่เลือก ไม่ใช่เพียงโปรแกรมไม่ crash

## Targets หลังได้ arbitrary write/allocation

| สภาพ | Target ที่ควรมองหา |
|---|---|
| มี application callback | callback/vtable ก่อนเสมอ |
| Partial RELRO | GOT entry ที่ trigger ได้ |
| Full RELRO | object pointer, stack, data-only, FSOP ตาม version |
| glibc ≥ 2.34 | อย่าพึ่ง `__free_hook`/`__malloc_hook`; hooks ถูกถอดจากเส้นทางปกติ |
| Seccomp | วาง ORW chain หรือเปลี่ยน state เพื่ออ่าน flag |

## Heap debug checklist

```text
pwndbg> heap
pwndbg> bins
pwndbg> vis_heap_chunks
pwndbg> malloc_chunk ADDRESS
pwndbg> telescope ADDRESS 20
```

จดทุก allocation เป็นตาราง:

| handle | requested | chunk size | address | state/bin |
|---|---:|---:|---|---|
| A | 0x28 | 0x40 | ... | allocated |
| B | 0x28 | 0x40 | ... | tcache |

ถ้าไม่รู้ว่าขณะใด chunk อยู่ bin ไหน แปลว่ายังไม่ควรเขียน poison payload

## แนวแก้โค้ด

- กำหนด ownership ให้ชัดและ clear pointer หลัง free
- ป้องกัน duplicate handle/alias
- เก็บ state `allocated/deleted` และตรวจทุก operation
- bound copy ด้วย allocation size จริง
- ใช้ ASan, hardened allocator และ fuzzing
- ใน C++ ใช้ RAII/smart pointer โดยระวัง reference cycle และ callback lifetime
