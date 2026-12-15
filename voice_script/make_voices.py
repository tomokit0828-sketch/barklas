# EYEZAC の足りない台詞を ElevenLabs の API で1本ずつ作る（自分のパソコンで実行）
# 使い方: ELEVEN_API_KEY=... VOICE_ID=... python3 make_voices.py
import csv, os, sys, time, requests
KEY = os.environ.get('ELEVEN_API_KEY'); VOICE = os.environ.get('VOICE_ID')
MODEL = os.environ.get('MODEL_ID', 'eleven_multilingual_v2')
if not KEY or not VOICE: sys.exit('ELEVEN_API_KEY と VOICE_ID を指定してください')
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, 'voices'); os.makedirs(out, exist_ok=True)
rows = list(csv.DictReader(open(os.path.join(here, 'eyezac_missing_lines.csv'), encoding='utf-8-sig')))
for r in rows:
    path = os.path.join(out, f"ez_{r['id']}.mp3")
    if os.path.exists(path): continue
    for tries in range(4):
        res = requests.post(f'https://api.elevenlabs.io/v1/text-to-speech/{VOICE}',
            headers={'xi-api-key': KEY, 'accept': 'audio/mpeg'},
            json={'text': r['text_to_speak'], 'model_id': MODEL,
                  'voice_settings': {'stability': .45, 'similarity_boost': .75, 'style': .1}})
        if res.ok: open(path, 'wb').write(res.content); print('ok', r['id'], r['text_on_screen']); break
        print('retry', r['id'], res.status_code, res.text[:120]); time.sleep(2 + tries * 3)
    time.sleep(.4)
print('done:', len(os.listdir(out)), 'files in', out)
