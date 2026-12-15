/* Golden rectangular polyline, stored in the same 256 bytes as 16 grid segments.
 * Rasterize on YUV422 pairs, mirror after rounding to keep all four masks exact. */
static unsigned plot_guide(const z50_osd_t *os,const grid_t *g,unsigned show,
                           unsigned xbase,unsigned ybase,unsigned width,unsigned height,unsigned small) {
    unsigned changed=0;
    int path=g->kind>=2;
    int w=width,h=height;
    if (path) {
        if (w*2000>h*1618) w=h*1618/2000;
        else h=w*2000/1618;
        xbase+=2*((width-w)/2);  /* width in pairs, base in pixels */
        ybase+=height/2-h/2;
    }
    int lastx=w-1,lasty=h-1-(path && !small);
    for (unsigned k=0;k+(path?1:0)<g->count;k++) {
        int x,y,x1,y1;
        if (path) {
            const uint16_t *v=g->point[k],*u=g->point[k+1];
            x=(v[0]*lastx+500)/1000; y=(v[1]*lasty+500)/1000;
            x1=(u[0]*lastx+500)/1000; y1=(u[1]*lasty+500)/1000;
        } else {
            const unsigned *v=g->line[k];
            x=(v[0]*lastx+500)/1000; y=(v[1]*lasty+500)/1000;
            x1=(v[2]*lastx+500)/1000; y1=(v[3]*lasty+500)/1000;
        }
        if (x>lastx || y>lasty || x1>lastx || y1>lasty) continue;
        int dx=x1>x?x1-x:x-x1, dy=y1>y?y-y1:y1-y;
        int sx=x<x1?1:-1,sy=y<y1?1:-1,err=dx+dy;
        for (;;) {
            unsigned px=xbase+2*(path && ((g->kind-2)&1)?lastx-x:x);
            unsigned py=ybase+(path && ((g->kind-2)&2)?lasty-y:y);
            if (small) *(uint32_t *)(os->color+py*os->color_stride+px*2)=g->color;
            else {
                changed+=grid_pixel(os,px,py,g->color,show);
                if (path) changed+=grid_pixel(os,px,py+1,g->color,show);
            }
            if (x==x1 && y==y1) break;
            int e=err*2;
            if (e>=dy) {err+=dy;x+=sx;}
            if (e<=dx) {err+=dx;y+=sy;}
        }
    }
    return changed;
}

