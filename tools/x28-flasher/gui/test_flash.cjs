// Run: node tools/x28-flasher/gui/test_flash.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const html = fs.readFileSync(`${__dirname}/index.html`, 'utf8');
const source = html.slice(html.indexOf('const leaf ='), html.indexOf('function viewWrite('));
const render = new Function('S', 'esc', 'busy', `${source}; return flashForm();`);
const S = {st: {build: {images: [], backups: ['/backup'], rehearsals: [], stale_rehearsals: 0}}};
const draw = () => render(S, (s) => s, () => false);
assert(draw().includes('data-act="confirm-write" disabled'));
S.flSource = 'backup';
S.flSlot = 'b';
S.flBackupRootfs = 'a';
let view = draw();
assert(!view.includes('data-act="confirm-write" disabled'));
assert(view.includes('id="fl-backup-rootfs"'));
assert(view.includes('name="fl-slot" value="b" checked'));
assert(!view.includes('id="fl-image"'));
assert(!view.includes('id="fl-rehearse"'));
assert(view.includes('not a full-device restore'));
S.flSource = 'full';
view = draw();
<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
assert(view.includes('Partitions from this backup'));
assert(view.includes('mtd00'));
assert(view.includes('value="preloader" checked'));
assert(view.includes('id="fl-all"'));
<<<<<<< HEAD
=======
=======
assert(view.includes('Entire backup'));
assert(view.includes('every captured partition'));
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
assert(!view.includes('id="fl-backup-rootfs"'));
assert(!view.includes('name="fl-slot"'));
assert(!view.includes('id="fl-rehearse"'));
assert(!view.includes('data-act="confirm-write" disabled'));
<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
S.flOnly = ['misc'];
view = draw();
assert(view.includes('value="misc" checked'));
assert(!view.includes('value="preloader" checked'));
S.flOnly = [];
assert(draw().includes('Choose at least one partition.'));
assert(draw().includes('data-act="confirm-write" disabled'));
S.flOnly = null;
<<<<<<< HEAD
=======
=======
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
S.flBackup = '/custom-backup';
assert(draw().includes('value="/custom-backup"'));
S.st.build.backups = [];
S.flBackup = '';
assert(draw().includes('placeholder="Folder of your complete verified backup"'));
assert(!draw().includes('data-act="confirm-write" disabled'));
S.flSource = 'image';
S.st.build.images = ['/built'];
view = draw();
assert(view.includes('id="fl-image"'));
assert(view.includes('id="fl-rehearse"'));
assert(!view.includes('id="fl-backup-rootfs"'));
assert(!view.includes('data-act="confirm-write" disabled'));
console.log('flash source selection ok');
