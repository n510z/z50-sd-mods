.syntax unified
.thumb
.section .entry,"ax"
.global preflight,select_mode,gate,pause_worker
.global mod01,sd_apply,route,commit,frame,badge,afn_entry,tkhd_entry
.global arg_og,arg_169,label_og,label_169,badge_og,badge_169
.equ same_text, 0x11e196bf          @ returns 1 when two C strings are equal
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

@ ---- XW: second WIDE profile (mode 6). Replaces the XF stubs at the same sites. ----
@ 0x11e13fc4 MOD01 parser: OG25:72/60 -> mode 5 (full sensor, tagged), OG25:72/61 -> mode 6 (16:9 crop).
.thumb_func
mod01:
 bl same_text                @ the original comparison (r0 = argument, r1 = stock string)
 cmp r0,#0
 it ne
 ldrne.w pc,=0x11e13fcf
 mov r0,r6
 ldr r1,=arg_og
 bl same_text
 cbz r0,try169
 movs r3,#5
 ldr r2,=label_og
 b store
try169:
 mov r0,r6
 ldr r1,=arg_169
 bl same_text
 cmp r0,#0
 it eq
 ldreq.w pc,=0x11e1412d
 movs r3,#6
 ldr r2,=label_169
store:
 str.w r3,[r8,#0x10c]
 mov r3,r2
 ldr.w pc,=0x11e13fd1
@ 0x11e14b5e sd_apply: accept 0..3, 5 and 6
.thumb_func
sd_apply:
 cmp r3,#5
 beq 1f
 cmp r3,#6
 beq 1f
 cmp r3,#3
 bls 1f
 ldr.w pc,=0x11e14b63
1:
 ldr.w pc,=0x11e14b69
@ 0x11e14404 route both WIDE modes through OG25 (the original mode stays in [sp])
.thumb_func
route:
 mov r5,r0
 mov sb,r1
 cmp r5,#5
 beq 1f
 cmp r5,#6
 bne 2f
1:
 movs r5,#3
2:
 ldr.w pc,=0x11e14409
@ 0x11e14464 commit: either WIDE mode publishes the allocator tag
.thumb_func
commit:
 ldr r0,[sp]
 subs r0,#5
 cmp r0,#1
 ite ls
 ldrls r0,=0x39303457
 movhi r0,#0
 ldr r1,=0xd038eae8
 str r0,[r1]
 dmb ish
 cmp r4,#0
 it ne
 ldrne.w pc,=0x11e144e7
 ldr.w pc,=0x11e14469
@ 0x11e153ac FRAME list accepts both WIDE modes
.thumb_func
frame:
 cmp r2,#5
 beq 1f
 cmp r2,#6
 beq 1f
 subs r2,#2
 cmp r2,#1
 it hi
 ldrhi.w pc,=0x11e153bf
1:
 ldr.w pc,=0x11e153b3
@ 0x11e1fa2a badge text: r3 = 25p badge, r2 = 30p badge; continues in the XQ display routine like the XF/XQ stub
.thumb_func
badge:
 push {r0,r1,ip,lr}
 bl wide_kind
 ldr r3,=0x11e1fb90
 cmp r0,#5
 it eq
 ldreq r3,=badge_og
 cmp r0,#6
 it eq
 ldreq r3,=badge_169
 ldr r2,=0x11e1fb9c
 pop {r0,r1,ip,lr}
 ldr.w pc,=0x11e155f1
@ 0x10127c8e WI AFN table (generic scaler). Mode 6 + 4096x2304 output: use a centred
@ source band of w*2304/4096 rows, so both steps are equal (square pixels).
@ Arguments: r0 w, r1 h, r2 crop w, r3 crop h, [sp] x, [sp+4] y, [sp+8] out w, [sp+12] out h.
.thumb_func
afn_entry:
 push {r0,r1,r2,r3,r4,r5,lr}
 ldr r4,[sp,#36]
 cmp.w r4,#4096
 bne 1f
 ldr r4,[sp,#40]
 movw r5,#2304
 cmp r4,r5
 bne 1f
 bl wide_kind
 cmp r0,#6
 bne 1f
 ldr r0,[sp]
 ldr r1,[sp,#4]
 movw r5,#2304
 mul r4,r0,r5
 add.w r4,r4,#2048
 lsrs r4,r4,#12
 cmp r4,r1
 bhs 1f
 subs r5,r1,r4
 lsrs r5,r5,#1
 ldr r2,[sp,#32]
 add r2,r5
 str r2,[sp,#32]
 ldr r3,[sp,#12]
 cmp r3,r1
 it eq
 streq r4,[sp,#12]
 str r4,[sp,#4]
1:
 pop {r0,r1,r2,r3,r4,r5,lr}
 push.w {r2,r3,r4,r5,r6,r7,r8,r9,r10,r11,r12,lr}
 mov r3,r0
 subs r4,r3,#1
 ldrd r7,ip,[sp,#0x30]
 ldr.w pc,=0x10127c9b
@ 0x102c49be video tkhd width/height: mode 5 stores display width 3456 (3:2, PAR 27/32).
.thumb_func
tkhd_entry:
 ldr.w r1,[r4,#0x430]
 cmp.w r1,#4096
 bne 1f
 ldr.w r2,[r4,#0x434]
 movw r3,#2304
 cmp r2,r3
 bne 1f
 push {r1,r2}
 bl wide_kind
 pop {r1,r2}
 cmp r0,#5
 it eq
 movweq r1,#3456
1:
 addw r0,r4,#0x12d
 ldr ip,=0x10414b01
 blx ip
 ldr.w pc,=0x102c49cb
.ltorg
.balign 4
arg_og: .asciz "OG25:72/60"
.balign 4
arg_169: .asciz "OG25:72/61"
.balign 4
label_og: .asciz "OG 4096x2304 TAG"
.balign 4
label_169: .asciz "16x9 4096x2304 25p"
.balign 4
badge_og: .asciz "OG 4096 TAG"
.balign 4
badge_169: .asciz "4K 16x9 25P"
.balign 4
