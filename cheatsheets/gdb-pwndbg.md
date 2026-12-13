# GDB / pwndbg cheatsheet

## Recon

```text
checksec                 # protections
vmmap                    # mappings
info functions           # symbols
info address main
got                      # GOT entries
plt                      # PLT entries
```

## Break/step

```text
b main
b *0x401234
r
c
si                       # one instruction
ni                       # next instruction
finish
```

## Registers and memory

```text
info registers
p/x $rsp
x/gx $rsp
x/20gx $rsp
x/32bx ADDRESS
x/s ADDRESS
x/10i $rip
telescope $rsp 30
hexdump ADDRESS 0x100
```

## Stack overflow

```text
cyclic 400
cyclic -l VALUE
retaddr
canary
```

## Heap

```text
heap
bins
vis_heap_chunks
malloc_chunk ADDRESS
tcachebins
fastbins
```

## Watchpoints

```text
watch *(long *)ADDRESS
rwatch *(long *)ADDRESS
awatch *(long *)ADDRESS
```

## Useful shell commands

```bash
objdump -d -M intel ./chall | less
readelf -sW ./chall
readelf -rW ./chall
ROPgadget --binary ./chall --only 'pop|ret|syscall'
one_gadget ./libc.so.6
```
