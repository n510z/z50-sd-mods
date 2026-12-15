.syntax unified
.thumb
/* Reuse XM's existing per-boot state. Last 2 control words were reserved.
 * A single outstanding request; a later menu selection cancels it. */
.section .armq,"ax"
.thumb_func
.global armq
armq:
 cmp r4,#0
 beq regular
 add.w r2,r4,#0x1600
 movs r3,#0
 str r3,[r2,#0x9c]
 cmp r5,#2
 it eq
 moveq r3,#1
 str r3,[r2,#0x98]
 dmb ish
 beq pending
regular:
 ldr r3,=0x11e1e2e0
 ldr r3,[r3,r10,lsl #2]
 blx r3
pending:
 ldr.w pc,=0x11e144af
.ltorg
/* The menu has already submitted 1,4,0. This is the badge worker, not the menu task.
 * Counts the existing 32 or 70 ms sleeps. XS: at least 29 before settling (XQ/XR 116);
 * 13 consecutive samples, reset on any layout discrepancy. */
.section .tick,"ax"
.thumb_func
.global tick
tick:
 push {r4,r5,r6,lr}
 mov r4,r0
 addw r5,r0,#0xffc
 add.w r5,r5,#0x680
 ldr r6,[r5,#0x1c]
 cbz r6,pass
 cmp r6,#512
 bhs cancel
 bl guard
 cbz r0,cancel
 adds r6,#1
 uxtb r0,r6
 cbz r0,cancel
 str r6,[r5,#0x1c]
 cmp r0,#30
 blo wait
 lsrs r0,r6,#8
 bl match
 cbz r0,reset
 ldr r0,[r5,#0x20]
 adds r0,#1
 cmp r0,#13
 blo store
 b.w commit
reset:
 movs r0,#0
store:
 str r0,[r5,#0x20]
wait:
 movs r0,#31
 pop {r4,r5,r6,pc}
cancel:
 movs r0,#0
 str r0,[r5,#0x1c]
pass:
 mov r0,r4
 pop.w {r4,r5,r6,lr}
 ldr.w pc,=0x11e1bbfd
.ltorg
.section .commit,"ax"
.thumb_func
commit:
 cmp r6,#256
 bhs.w cancel
 ldr r1,[r5,#0x1c]
 cmp r6,r1
 bne.w pass
 movs r0,#0
 str r0,[r5,#0x20]
 movw r0,#257
 str r0,[r5,#0x1c]
 ldr r3,=0x10429b8b
 blx r3
 b.w wait
.ltorg
.section .guard,"ax"
.thumb_func
guard:
 ldr r1,[r4,#0xa9c]
 cmp r1,#2
 bne invalid
 ldr r1,=0xc24df5f4
 ldr r1,[r1]
 cmp r1,#1
 bne invalid

 ldr r2,=0x11e192a8
 ldr r1,[r2,#32]
 ldr r1,[r1]
 cbnz r1,invalid
 ldr r1,[r2,#36]
 ldr r1,[r1]
 cbnz r1,invalid
 movs r0,#1
 bx lr
invalid:
 movs r0,#0
 bx lr
.ltorg
/* Table indexes are the existing fixed USB pages 8..14. No user supplied addresses.
 * XR: loop entry 0 is the XJ map marker 0xd038eaec. XJ writes it only when a UHD layout
 * is committed (0x10121e48: tag or 0) or built cold (0x101217a0: 0), never on the way to
 * Full HD. After an earlier OG30 the Full HD phase therefore still shows the WV tag
 * (XQ camera snapshot 16.12.2026: Full HD pools + map 0x33475657 -> no second request,
 * 1080p files). Phase 0 accepts 0 or the tag; phase 1 still needs exactly the tag.
 * Sensor word = page 14 (0xc18fae0c), read through the page table to keep the slot size.
 * XS: phase 1 (OG30 ready; also every badge paint) checks only the layout identity: map, 7 pool
 * words, active profile, tall = the first 10 loop entries. REC, error, movie_prep 0xc18c0609 and the
 * busy/wait flags change in normal Live View / REC and made the badge blink between XR 2160 30P and
 * OG30 WAIT. Phase 0 (before the switch is committed) still checks all 20 + movie_prep. */
.section .match,"ax"
.thumb_func
match:
 push {r4,r5,r6,r7,lr}
 ldr r1,=0x11e192a8
 ldr r4,[r1]
 ldr r4,[r4]
 ldr r5,=0x3154474f
 cmp r4,r5
 bne failed
 adr r2,indices
 adr r3,values
 add.w r3,r3,r0,lsl #5
 ldr r4,[r1,#56]
 ldrb r4,[r4]
 adds r4,r0
 cmp r4,#6
 bne failed
 ldr r4,=0xc261ef00
 ldrb r4,[r4]
 subs r4,#2
 cmp r4,r0
 bne failed
 cbnz r0,layout
 ldr r4,=0xc18c0609
 ldrb r4,[r4]
 cbnz r4,failed
layout:
 ldr r4,[r1,#8]
 ldr r4,[r4,#8]
 cbnz r4,failed
 movs r7,#20
 lsrs r7,r0
 movs r6,#0
again:
 ldrb r4,[r2],#1
 ldr r4,[r1,r4,lsl #2]
 ldr r4,[r4]
 movs r5,#0
 cmp r6,#8
 it lo
 ldrlo r5,[r3],#4
 it eq
 ldreq r5,=0x3154474f
 cmp r4,r5
 beq same
 cbnz r6,failed
 ldr r5,wvtag
 cmp r4,r5
 bne failed
same:
 adds r6,#1
 cmp r6,r7
 blo again
 movs r0,#1
 pop {r4,r5,r6,r7,pc}
failed:
 movs r0,#0
 pop {r4,r5,r6,r7,pc}
.align 2
indices:
.byte 3,4,5,6,7,20,21,26,1,2,8,9,16,17,18,19,22,23,24,25
values:
.word 0,0xefc2c000,0x8af00000,0xbb4e8000,0x305e8000,0xef194000,0xede3b000,0x1359000
wvtag:
.word 0x33475657,0xf236ac00,0x8af00000,0xb987d000,0x2e97d000,0xf1c5ac00,0xede3b000,0x3e1fc00
.ltorg
.section .display,"ax"
.thumb_func
.global display
display:
 cmp r6,#30
 blo done
 bhi retry
 push {r2,r3}
 movs r0,#1
 bl match
 pop {r2,r3}
 cbnz r0,done
retry:
 ldr r2,=0x11e1fee4
done:
 ldr.w pc,=0x11e1fa2f
.ltorg
.section .bridge,"ax"
.thumb_func
.global bridge
bridge:
 add r0,sp,#0x48
 ldr r1,=0xc1816744
 bl route
 cbz r0,failedopen
 ldr.w pc,=0x102c07b5
failedopen:
 ldr.w pc,=0x102c07f9
.ltorg
.section .info,"ax"
.thumb_func
.global info
info:
 cmp r5,#15
 bne unsupported
 .byte 3,240,192,251
 cbz r0,unsupported
 addw r0,r0,#0xffc
 add.w r0,r0,#0x690
 ldm r0,{r0,r1,r2,r3}
 strd r0,r1,[sp,#0x28]
 strd r2,r3,[sp,#0x30]
 ldr.w pc,=0x11e1f4f3
unsupported:
 ldr.w pc,=0x11e1f4ed
.ltorg
