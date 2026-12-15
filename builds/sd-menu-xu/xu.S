/* SPDX-License-Identifier: GPL-3.0-or-later */
.syntax unified
.thumb
/* Run the original source setup. For the ten OG25 surfaces keep the full
 * width, both base pointers and the physical UV offset. Limit only rows. */
.section .window,"ax"
.global window
.thumb_func
window:
 ldr r0,=0xc1f592d8
 ldr ip,=0x10463c6f
 blx ip
 ldr r0,=0xc1f592d8
 ldr r1,[r5,#8]
 cmp.w r1,#3840
 bne resume
 ldr r2,[r5,#12]
 cmp.w r2,#2560
 bne resume
 ldr r1,[r5]
 ldr r2,[r5,#4]
 subs r2,r2,r1
 cmp.w r2,#0x960000
 bne resume
 ldr r2,=0xc1f7684c
 ldr r3,[r2,#40]
 cbnz r3,resume
 ldr r3,[r2]
 ldr ip,[r2,#4]
 sub ip,ip,r3
 cmp.w ip,#0xe10000
 bne resume
 movs r3,#10
check:
 ldr ip,[r2],#4
 cmp ip,r1
 beq found
 subs r3,#1
 bne check
 b resume
found:
 movw r2,#2160
 strh r2,[r0,#0x34]
 str r2,[r5,#12]
 add r0,r5,#16
 bl letterbox
 add r0,r5,#32
 bl letterbox
 ldr r0,=0xc1f592d8
resume:
 ldr.w pc,=0x1046445d
.ltorg

/* For native contiguous LCD YUV420 targets only. The player can use
 * either output. Advance both planes without changing either pitch. */
.section .letterbox,"ax"
.global letterbox
.thumb_func
letterbox:
 push {r4-r8,lr}
 mov r4,r0
 ldm r0,{r1,r2,r3}
 cmp.w r1,#0x80000000
 blo out
 cmp.w r1,#0xff000000
 bhs out
 tst r1,#31
 bne out
 ldr r5,[r4,#12]
 mul r6,r3,r5
 subs r2,r2,r1
 cmp r2,r6
 bne out
 cmp.w r3,#720
 bne inset
 cmp.w r5,#480
 bne out
 movs r7,#40
 movs r8,#36
 b pad
inset:
 cmp.w r3,#576
 bne out
 cmp.w r5,#384
 bne out
 movs r7,#30
 movs r8,#30
pad:
 subs r5,r5,r7
 sub r5,r5,r8
 str r5,[r4,#12]
 mul r7,r3,r7
 mul r8,r3,r8
 mov.w r5,#0x10101010
plane:
 ldr r0,[r4]
 adds r1,r0,r7
 str r1,[r4]
 mov r1,r7
 mov r2,r5
 bl fill
 ldr r0,[r4]
 subs r0,r0,r7
 add r0,r6
 sub r0,r8
 mov r1,r8
 mov r2,r5
 bl fill
 cmp.w r5,#0x80808080
 beq out
 mov.w r5,#0x80808080
 adds r4,#4
 lsrs r6,#1
 lsrs r7,#1
 lsr r8,r8,#1
 b plane
out:
 pop {r4-r8,pc}

/* Counts are multiples of 16. Publish just the four margins before DMA. */
.section .fill,"ax"
.global fill
.thumb_func
fill:
 push {r4,r5}
 mov r3,r2
 mov r4,r2
 mov r5,r2
 add ip,r0,r1
loop:
 stm r0!,{r2-r5}
 cmp r0,ip
 blo loop
 subs r0,r0,r1
 pop {r4,r5}
 ldr.w pc,=0x101db011
.ltorg

/* Handle a page cleared after the submission hook. Keep the original
 * 32/70 ms delay budget and do not run the profile transition from here. */
.section .refresh,"ax"
.global refresh
.thumb_func
refresh:
 push {r5,r6}
 mov r5,r0

 add.w r1,r4,#0x1600
 ldr r1,[r1,#0x98]
 cbnz r1,tail
again:
 mov r0,r4
 ldr r3,=0x11e1bbfd
 blx r3
 cbz r0,tail
 cmp r5,#6
 bls tail
 mov r6,r0
 movs r0,#6
 ldr r3,[r7,#0xd8]
 blx r3
 subs r5,#6
 mov r0,r6
 ldr r3,=0x11e1f9e1
 blx r3
 b again
tail:
 mov r0,r5
 pop {r5,r6}
 ldr r3,[r7,#0xd8]
 blx r3
 ldr r3,=0x11e16d7b
 bx r3
.ltorg

