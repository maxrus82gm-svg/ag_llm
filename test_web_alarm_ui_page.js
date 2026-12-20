'use strict';

const {execFileSync} = require('node:child_process');

const page = execFileSync('python', [
  '-B', '-X', 'utf8', '-c',
  'import sys; from web_alarm.ui import INDEX_HTML; sys.stdout.buffer.write(INDEX_HTML.encode("utf-8"))',
], {cwd: __dirname, encoding: 'utf8', windowsHide: true});
const script = page.match(/<script>([\s\S]*?)<\/script>/)[1];

module.exports = {page, script};
