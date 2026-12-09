# X-CYBER: the main decoder (tunnel mode) went straight to amvideo, so interlaced
# SD and 1080i channels showed unblended fields (shaking channel logos). Put the
# deinterlacer in that one path; PiP (videopip) and mosaic keep their own paths.
python xc_main_deinterlace() {
    import os
    f = os.path.join(d.getVar('S'), 'drivers/frame_provider/decoder/utils/vdec.c')
    s = open(f).read()
    old = ('} else if (p->frame_base_video_path == FRAME_BASE_PATH_TUNNEL_MODE) {\n'
           '\t\t\tsnprintf(vdec->vfm_map_chain, VDEC_MAP_NAME_SIZE,\n'
           '\t\t\t\t"%s %s", vdec->vf_provider_name,\n'
           '\t\t\t\t"amvideo");')
    if old not in s:
        bb.fatal("vdec.c: tunnel mode path not found")
    open(f, 'w').write(s.replace(old, old.replace('"amvideo");', '"deinterlace amvideo");'), 1))
}
do_patch[postfuncs] += "${@'xc_main_deinterlace' if d.getVar('MACHINE') == 'xcyber' else ''}"
