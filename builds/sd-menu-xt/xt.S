/* SPDX-License-Identifier: GPL-3.0-or-later */
.syntax unified
.thumb
/* The only caller of 1046437a is 104f4432. First let Nikon build its input
 * descriptor, preserving both physical pitches. Then change the read window
 * and the dimensions used to compute both scaler commands, not the DPB. */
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
 /* 3:2, multiples of 32. Keep 72 rows of margin before the wrap. */
 add.w r1,r1,#320
 str r1,[r0,#16]
 add.w r1,r1,#0x960000
 str r1,[r0,#20]
 movw r1,#3168
 movw r2,#2112
 strh r1,[r0,#0x32]
 strh r2,[r0,#0x34]
 str r1,[r5,#8]
 str r2,[r5,#12]
resume:
 ldr.w pc,=0x1046445d
.ltorg

/* 10370766 builds the OSD plane list. The color address for item zero
 * was sent at 103707ca. Reproduce uxtb + call + cbz at 103707ec, and
 * after a successful alpha submission paint that exact page. Never call
 * the profile switcher from the display path. */
.section .submit,"ax"
.global submit
.thumb_func
submit:
 uxtb r2,r4
 ldr ip,=0x10267d3f
 blx ip
 cmp r0,#0
 bne failed
 cmp r4,#0
 bne success
 cmp r10,#0
 bne success
 ldr r1,[r6]
 ldr r1,[r1,#4]
 cmp.w r1,#0x4000
 bne success
 ldr r1,[sp,#0x0c]
 ldr r2,=0x01e002d0
 cmp r1,r2
 bne success
 ldr r1,[sp,#0x20]
 cbz r1,success
 ldr r1,[sp,#0x18]
 ldr r2,=0x02d005a0
 cmp r1,r2
 bne success
 ldr r1,[r8,#8]
 ldr r2,[sp,#0x24]
 adds r1,r1,r2
 ldr r2,[sp,#0x14]
 cmp.w r1,#0x80000000
 blo success
 cmp.w r1,#0xff000000
 bhs success
 tst.w r1,#31
 bne success
 subs r3,r2,r1
 ldr ip,=0xa8c00
 cmp r3,ip
 bne success
 push {r1,r2}
 ldr ip,=0x11e19671
 blx ip
 cbz r0,skip
 add.w r1,r0,#0x1600
 ldr r2,[r1,#0x80]
 ldr r3,=0x314b5850
 cmp r2,r3
 bne skip
 ldr r2,[r1,#0x98]
 movs r3,#31
 cbnz r2,ready
 ldr ip,=0x11e1bbfd
 blx ip
 mov r3,r0
 cbz r3,skip
ready:
 ldm sp,{r1,r2}
 bl paint_pair
skip:
 add sp,#8
success:
 movs r0,#0
 ldr.w pc,=0x10370809
failed:
 ldr.w pc,=0x103707f5
.ltorg
.section .pair,"ax"
.global paint_pair
/* Same stack frame, checks and cleanup as 11e1f9e0. The register pair
 * may still point to the previous page while a new pair is submitted. */
.thumb_func
paint_pair:
 push.w {r4-r11,lr}
 sub sp,#0x24
 mov r6,r3
 mov r4,r1
 mov r5,r2
 add r0,sp,#0x10
 ldr ip,=0x11e1a641
 blx ip
 cbz r0,continue
 strd r4,r5,[sp,#0x10]
 ldr r1,=0x02d005a0
 str r1,[sp,#0x1c]
continue:
 ldr.w pc,=0x11e1f9ef
.ltorg


