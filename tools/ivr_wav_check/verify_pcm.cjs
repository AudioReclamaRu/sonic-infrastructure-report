// Run with Node.js >=18 and FFmpeg on PATH. No network or audio devices.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const core = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const {fixture, assess, pcmCopy, parseWav, canCopy} = vm.runInNewContext(core + '\n;({fixture,assess,pcmCopy,parseWav,canCopy})');
const raw = b => b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
function decode(source) {
  return execFileSync('ffmpeg',['-v','error','-f','wav','-i','pipe:0','-f','s16le','-acodec','pcm_s16le','pipe:1'],
    {input:Buffer.from(source),maxBuffer:34*1024*1024});
}
function verify(source) {
  const prior = Buffer.from(new Uint8Array(source));
  const result = pcmCopy(source);
  assert.equal(assess(result,'cx').status,'match');
  assert.equal(assess(result,'eltex').status,'mismatch');
  assert.equal(parseWav(result).dataOffset,44);
  assert.deepEqual(Buffer.from(result),Buffer.from(pcmCopy(result)));
  const samples = decode(source);
  assert.ok(decode(result).equals(samples),'PCM samples differ from FFmpeg');
  assert.ok(prior.equals(Buffer.from(source)),'input changed');
  return samples.length/2;
}
const a = fixture(6), p = fixture(1);
assert.equal(verify(a),3200);
assert.equal(verify(p),3200);
const all = Buffer.from(fixture(6));
for(let i=58;i<all.length;i++) all[i]=(i-58)%256;
assert.equal(new Set(all.subarray(58)).size,256);
assert.equal(verify(raw(all)),3200);
const comment = Buffer.from([74,85,78,75,3,0,0,0,65,66,67,0]);
const added = Buffer.concat([all.subarray(0,50),comment,all.subarray(50)]);
added.writeUInt32LE(added.length-8,4);
assert.ok(Buffer.from(pcmCopy(raw(added))).equals(Buffer.from(pcmCopy(raw(all)))));
assert.equal(verify(raw(added)),3200);
assert.throws(()=>pcmCopy(a.slice(0,-2)));
assert.throws(()=>pcmCopy(new ArrayBuffer(16)));
let wrong = a.slice(0);
new DataView(wrong).setUint16(20,7,true);
assert.throws(()=>pcmCopy(wrong));
wrong = p.slice(0);
new DataView(wrong).setUint32(24,16000,true);
new DataView(wrong).setUint32(28,32000,true);
assert.throws(()=>pcmCopy(wrong));
assert.equal(canCopy({...parseWav(a),data:16777216}),false);
console.log('PASS | all 256 A-law codes, PCM, odd chunk, idempotence, limits and negative controls');
module.exports = {verify,raw,assess};