from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile, subprocess, json, struct, math, os

here = Path(__file__).parent
checks=[]
chromium = os.environ.get('CHROME')
screens = os.environ.get('TEST_SCREENSHOTS_DIR')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=chromium,args=['--no-sandbox'])
    for width in (390,1440):
        with tempfile.TemporaryDirectory() as d:
            ctx=browser.new_context(viewport={'width':width,'height':900},accept_downloads=True)
            ctx.set_offline(True)
            p=ctx.new_page()
            err=[]
            remote=[]
            p.on('pageerror',lambda e:err.append(str(e)))
            p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
            p.goto((here/'index.html').resolve().as_uri())
            status=lambda: p.locator('#result').get_attribute('data-status')
            src=p.locator('#profile')
            assert status()=='none'
            p.locator('#pcm').click(); assert status()=='unknown'
            src.select_option('cx'); assert status()=='match'
            p.locator('#alaw').click(); assert status()=='mismatch'
            assert 'нужен PCM' in p.locator('#result').inner_text()
            src.select_option('eltex'); assert status()=='match'
            p.locator('#pcm').click(); assert status()=='mismatch'
            for tag,key,codec in [('alaw','eltex','pcm_alaw'),('pcm','cx','pcm_s16le')]:
                p.locator('#'+tag).click()
                src.select_option(key)
                with p.expect_download() as info:
                    p.locator('#download').click()
                dest=Path(d)/f'{tag}.wav'
                info.value.save_as(dest)
                actual=subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name,channels,sample_rate','-of','json',str(dest)])
                assert json.loads(actual)['streams'][0] == dict(codec_name=codec, sample_rate='8000', channels=1)
                p.locator('#file').set_input_files(dest)
                p.wait_for_function("document.querySelector('#result').dataset.status==='match'")
            decode=lambda name: struct.unpack('<3200h',subprocess.check_output(['ffmpeg','-v','error','-i',str(Path(d)/name),'-f','s16le','-acodec','pcm_s16le','-']))
            pcm,alaw=decode('pcm.wav'),decode('alaw.wav')
            correlation=sum(x*y for x,y in zip(pcm,alaw))/math.sqrt(sum(x*x for x in pcm)*sum(y*y for y in alaw))
            assert correlation > .99, correlation
            # Keep the same bytes but change the name and MIME type.
            src.select_option('cx')
            p.locator('#file').set_input_files(dict(name='private-name.mp3',mimeType='audio/mpeg',buffer=(Path(d)/'alaw.wav').read_bytes()))
            p.wait_for_function("document.querySelector('#result').dataset.name==='check'")
            assert status()=='mismatch'
            report=p.locator('#report').input_value()
            assert 'private-name' not in report and '0.400' in report and 'A-law' in report
            p.locator('#listen').click()
            p.locator('#player').evaluate('async a => { a.muted=true; await a.play(); a.pause() }')
            with p.expect_download() as info:
                p.locator('#save').click()
            assert info.value.suggested_filename=='ivr-pcm16-8000.wav'
            copy=Path(d)/'copy.wav'
            info.value.save_as(copy)
            assert decode('copy.wav')==alaw
            p.locator('#file').set_input_files(copy)
            p.wait_for_function("document.querySelector('#result').dataset.status==='match'")
            assert p.locator('#player').is_hidden()
            assert p.locator('#result').get_attribute('data-name')==''
            bad=Path(d)/'truncated.wav'
            bad.write_bytes(dest.read_bytes()[:-2])
            p.locator('#file').set_input_files(bad)
            p.wait_for_function("document.querySelector('#result').dataset.status==='invalid'")
            assert 'длиной' in p.locator('#result').inner_text()
            assert p.locator('#save').is_hidden() and not p.locator('#report').input_value()
            p.locator('#file').set_input_files(dict(name='fake.wav',mimeType='audio/wav',buffer=b'Random file'))
            p.wait_for_function("document.querySelector('#result').innerText.includes('не поддерживаемый')")
            p.locator('#file').set_input_files(dict(name='too-big.wav',mimeType='audio/wav',buffer=bytes(32*1024*1024+1)))
            p.wait_for_function("document.querySelector('#result').innerText.includes('больше')")
            buyer=p.locator('#buyer')
            buyer.select_option('person'); assert p.locator('#route a').get_attribute('href')=='https://audio.plus/'
            buyer.select_option('business'); assert '/audio/' in p.locator('#route a').get_attribute('href')
            buyer.select_option(''); assert p.locator('#route a').count()==0
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not err and not remote, (err,remote)
            p.locator('#alaw').click();src.select_option('cx')
            if screens:
                Path(screens).mkdir(parents=True,exist_ok=True)
                p.screenshot(path=str(Path(screens)/f'{width}.png'),full_page=True)
            checks.append(width)
            ctx.close()
    browser.close()
print('PASS: offline Chromium at',checks,'— paired positive/negative, malformed and oversize inputs, real upload and downloads, ffprobe, all buyer routes, zero outgoing HTTP.')
