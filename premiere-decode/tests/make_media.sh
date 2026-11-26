#!/bin/bash
# Makes the test media from nothing with ffmpeg. Run from anywhere: bash make_media.sh
set -e
M="$(cd "$(dirname "$0")" && pwd)/media"; mkdir -p "$M"
F() { ffmpeg -v error -y "$@"; }
ST='pan=stereo|c0=c0|c1=c0'
F -f lavfi -i testsrc2=size=1280x720:rate=25:duration=5 -f lavfi -i sine=frequency=1000:sample_rate=48000:duration=5 -filter_complex "[1:a]volume=-12dB,$ST[a]" -map 0:v -map "[a]" -c:v libx264 -pix_fmt yuv420p -b:v 600k -c:a aac -b:a 128k "$M/clipA_720p25_5s.mp4"
F -f lavfi -i testsrc=size=1280x720:rate=25:duration=10 -f lavfi -i sine=frequency=440:sample_rate=48000:duration=10 -filter_complex "[1:a]volume=-12dB,$ST[a]" -map 0:v -map "[a]" -c:v libx264 -pix_fmt yuv420p -b:v 600k -c:a aac -b:a 128k "$M/clipB_720p25_10s.mp4"
F -f lavfi -i smptebars=size=640x360:rate=25:duration=3 -c:v prores_ks -profile:v 0 -an "$M/clipC_prores_360p25_3s.mov"
F -f lavfi -i sine=frequency=1000:sample_rate=48000:duration=10 -filter_complex "volume=-12dB,$ST" -c:a pcm_s16le "$M/tone1k_stereo_10s.wav"
F -f lavfi -i sine=frequency=440:sample_rate=48000:duration=10 -af volume=-12dB -ac 1 -c:a pcm_s16le "$M/tone440_mono_10s.wav"
F -f lavfi -i anoisesrc=color=white:sample_rate=48000:duration=10:amplitude=0.25 -ac 2 -c:a pcm_s16le "$M/noise_stereo_10s.wav"
F -f lavfi -i sine=frequency=500:sample_rate=48000:duration=10 -f lavfi -i sine=frequency=1000:sample_rate=48000:duration=10 -f lavfi -i sine=frequency=2000:sample_rate=48000:duration=10 -f lavfi -i sine=frequency=4000:sample_rate=48000:duration=10 -filter_complex "[0:a][1:a][2:a][3:a]amerge=inputs=4,volume=-12dB[a]" -map "[a]" -c:a pcm_s16le "$M/multi4_tones_10s.wav"
F -f lavfi -i smptebars=size=1920x1080 -frames:v 1 "$M/still_1080.png"
F -f lavfi -i "color=c=black@0:size=640x360,format=rgba,drawbox=x=220:y=80:w=200:h=200:color=red@1:t=fill" -frames:v 1 "$M/overlay_alpha_360.png"
