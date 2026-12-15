.syntax unified
.thumb
.section .entry,"ax"
.global preflight,select_mode,gate,pause_worker
.thumb_func
preflight:
 mov r1,r4
 ldr r2,[sp]
 push {r3,lr}
 bl reserve
 pop {r3,lr}
 cmp r0,#1
 bne normal
 movs r0,#0
 ldr.w pc,=0x11e144af
normal:
 bx lr
.thumb_func
select_mode:
 cmp r6,#1
 bhi other
 mov r0,r4
 ldr r1,[sp]
 bl begin
 ldr.w pc,=0x11e144af
other:
 cbz r4,original
 movs r0,#0
 add.w r1,r4,#0x1600
 str r0,[r1,#0x8c]
 str r0,[r1,#0x98]
 dmb ish
original:
 ldr.w pc,=0x11e19191
.thumb_func
gate:
 str r6,[sp]
 bl reject
 mov r5,r0
 movs r0,#1
 ldr.w pc,=0x1026cb79
.thumb_func
pause_worker:
 mov r1,r4
 ldr.w r2,[r7,#0xd8]
 bl poll
 ldr.w pc,=0x11e16d7b
.ltorg
