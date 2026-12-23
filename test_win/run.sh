where ffmpeg || echo "brak ffmpeg w PATH, dobrze"
pip install -q imageio-ffmpeg numpy
export FF=$(python -c "import imageio_ffmpeg as i;print(i.get_ffmpeg_exe())")
python test_win/make.py
(cd test_win && npm init -y >/dev/null && npm i --silent playwright)
export PICKER_CONFIG='C:\lab\config.json' PICKER_NO_BROWSER=1 PICKER_CINEMETA=http://127.0.0.1:9 PICKER_KONSOLA=1
python stremio_picker.py > /c/lab/log.txt 2>&1 &
sleep 6
node test_win/t.js
echo LOG; cat /c/lab/log.txt; tasklist | grep -i ffmpeg || echo "zadnego ffmpeg w tle"
cat /c/lab/odtwarzacz.json
