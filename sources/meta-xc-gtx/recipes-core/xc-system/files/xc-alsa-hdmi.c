/*
 * XC: stereo plugin audio on HDMI.
 *
 * On the X-CYBER (GTMedia SoC audio) ALSA device 0 is SPDIF-B, which reaches
 * HDMI only for 8-channel passthrough; stereo HDMI is device 2. Plugins that
 * pick "the first ALSA device" (hw:0,0, plughw:0 ...) play to nowhere, and
 * plughw:0,2 skips the receiver volume. Preloaded
 * into enigma2, this redirects a playback open of card 0 device 0 to "default" (asound.conf:
 * plug, the Master softvol of the receiver volume, hw:0,2).
 * XC_ALSA_HDMI_LOG=1 logs every playback open to /tmp/xc-alsa-hdmi.log.
 */
#define _GNU_SOURCE
#include <alsa/asoundlib.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* card 0 by number or name, device 0 or none: hw:0, plughw:0,0,
 * hw:CARD=AMLAUGESOUND,DEV=0, sysdefault, sysdefault:CARD=AMLAUGESOUND ... */
static int is_first_device(const char *name)
{
	const char *args;
	if (!strcmp(name, "sysdefault"))
		return 1;
	if (!strncmp(name, "sysdefault:", 11))
		args = name + 11;
	else if (!strncmp(name, "plughw:", 7))
		args = name + 7;
	else if (!strncmp(name, "hw:", 3))
		args = name + 3;
	else
		return 0;
	char card[64] = "", dev[16] = "0";
	const char *comma = strchr(args, ',');
	size_t n = comma ? (size_t)(comma - args) : strlen(args);
	if (n >= sizeof(card))
		return 0;
	memcpy(card, args, n);
	card[n] = 0;
	if (comma)
		snprintf(dev, sizeof(dev), "%s", comma + 1);
	const char *c = !strncmp(card, "CARD=", 5) ? card + 5 : card;
	const char *d = !strncmp(dev, "DEV=", 4) ? dev + 4 : dev;
	if (strcmp(c, "0") && strcmp(c, "AMLAUGESOUND"))
		return 0;
	/* device 0 plays to nowhere; plughw:0,2 is HDMI but skips the volume (Master softvol) */
	return !strcmp(d, "0") || (!strncmp(name, "plughw:", 7) && !strcmp(d, "2"));
}

int snd_pcm_open(snd_pcm_t **pcm, const char *name, snd_pcm_stream_t stream, int mode)
{
	static int (*real_open)(snd_pcm_t **, const char *, snd_pcm_stream_t, int);
	if (!real_open)
		real_open = (int (*)(snd_pcm_t **, const char *, snd_pcm_stream_t, int))dlsym(RTLD_NEXT, "snd_pcm_open");
	const char *use = name;
	if (stream == SND_PCM_STREAM_PLAYBACK && name && is_first_device(name))
		use = "default";  /* asound.conf: plug -> Master softvol -> hw:0,2 */
	if (stream == SND_PCM_STREAM_PLAYBACK && getenv("XC_ALSA_HDMI_LOG"))
	{
		FILE *f = fopen("/tmp/xc-alsa-hdmi.log", "a");
		if (f)
		{
			fprintf(f, "%s -> %s\n", name ? name : "(null)", use ? use : "(null)");
			fclose(f);
		}
	}
	return real_open(pcm, use, stream, mode);
}
