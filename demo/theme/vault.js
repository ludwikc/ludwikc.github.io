// A small uncompressed ZIP for the four fixed UTF-8 sample files. No user input.
function packStarter(notes, folder) {
  const encode = text => new TextEncoder().encode(text);
  const local = [];
  const central = [];
  let offset = 0;
  let directorySize = 0;

  for (const note of notes) {
    const name = encode(folder + '/' + note.path);
    const body = encode(note.markdown);
    let crc = -1;
    for (const byte of body) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
    }
    const header = new DataView(new ArrayBuffer(30));
    header.setUint32(0, 0x04034b50, true);
    header.setUint16(4, 20, true);
    header.setUint16(6, 0x800, true);
    header.setUint16(12, 33, true); // Minimum DOS date.
    header.setUint32(14, ~crc, true);
    header.setUint32(18, body.length, true);
    header.setUint32(22, body.length, true);
    header.setUint16(26, name.length, true);
    local.push(header, name, body);

    const entry = new DataView(new ArrayBuffer(46));
    entry.setUint32(0, 0x02014b50, true);
    entry.setUint16(4, 20, true);
    new Uint8Array(entry.buffer).set(new Uint8Array(header.buffer, 4), 6);
    entry.setUint32(42, offset, true);
    central.push(entry, name);
    offset += header.byteLength + name.length + body.length;
    directorySize += entry.byteLength + name.length;
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, notes.length, true);
  end.setUint16(10, notes.length, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, offset, true);
  return new Blob([...local, ...central, end], {type:'application/zip'});
}

(() => {
  if (!document.querySelector('#vault')) return;
  const $ = selector => document.querySelector(selector);
  const all = selector => document.querySelectorAll(selector);
  const providers = {
    chatgpt: ['ChatGPT', 'openai.svg', 'Copy the sample prompt into ChatGPT. Save the Markdown it returns in your notes folder. A one-click ChatGPT connection is not available yet.'],
    claude: ['Claude', 'claude-color.svg', 'Copy the sample prompt into Claude or use a compatible MCP client with our local example. A one-click Claude connection is not available yet.'],
    ollama: ['Ollama', 'ollama.svg', 'Use Ollama with a local chat client and save the Markdown on this device. Choose a local model and keep cloud services off for a fully local workflow.']
  };
  const vaults = {
    business: {
      name: 'Solo business',
      prompt: 'I promised my readers four Friday guides. The first is out. Give me a Thursday writing routine, a place for ideas and a page to track my promise.',
      response: 'I drafted four linked notes. The progress page tracks the Friday streak separately from your writing routine and idea bank.',
      progress: 'Four Fridays · 1 of 4 guides published'
    },
    para: {
      name: 'Personal PARA',
      prompt: 'I just ran 3 km without stopping. My first 10K is in eight weeks. Organize my training plan, routine, routes and first milestone using PARA.',
      response: 'I put the 10K in Projects, the habit in Areas and routes in Resources. Your first 3K goes in Archives.',
      progress: 'First 10K · 3 km complete, 4 km next'
    }
  };
  const picker = $('#picker');
  const form = $('#preferences');
  const connection = $('#connection');
  const url = new URL(location.href);
  const choice = (key, options, fallback) => {
    const value = url.searchParams.get(key);
    return Object.hasOwn(options, value) ? value : fallback;
  };
  const state = {
    ai: choice('ai', providers, 'chatgpt'),
    vault: choice('vault', vaults, 'business'),
    mode: url.searchParams.get('mode') === 'progress' ? 'progress' : 'private'
  };
  let archiveURL;
  let copyTimer;
  let copyID = 0;
  function paintNotes() {
    const notes = window.opeStarters[state.vault];
    const list = $('#notes');
    list.replaceChildren();
    for (const [index, note] of notes.entries()) {
      const row = document.createElement('details');
      row.style.setProperty('--delay', index * 65 + 'ms');
      const [folder, file] = note.path.split('/');
      const summary = document.createElement('summary');
      summary.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg><span></span><i>/</i><b></b><small></small>';
      summary.querySelector('span').textContent = folder;
      summary.querySelector('b').textContent = file;
      const badge = summary.querySelector('small');
      const preview = !index && state.mode === 'progress';
      badge.textContent = preview ? 'Preview' : 'Private';
      if (preview) badge.className = 'preview';
      const body = document.createElement('pre');
      body.textContent = note.markdown;
      row.append(summary, body);
      list.append(row);
    }
    const download = $('#download');
    const folder = vaults[state.vault].name;
    if (archiveURL) URL.revokeObjectURL(archiveURL);
    archiveURL = URL.createObjectURL(packStarter(notes, folder));
    download.href = archiveURL;
    download.download = folder.replaceAll(' ', '-') + '.zip';
  }

  function render(updateURL = true) {
    const [name, icon] = providers[state.ai];
    const vault = vaults[state.vault];
    const isPublic = state.mode === 'progress';
    all('[data-name]').forEach(node => { node.textContent = name; });
    all('[data-icon]').forEach(node => { node.src = './brand/' + icon; });
    all('[data-vault]').forEach(node => { node.textContent = vault.name; });
    all('[data-provider]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.provider === state.ai)));
    all('[data-mode]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === state.mode)));
    $('#vault').dataset.ai = state.ai;
    $('#prompt').textContent = vault.prompt;
    $('#reply').textContent = vault.response + (isPublic ? ' Only your progress page is in the preview.' : ' All four drafts stay private.');
    $('#scope').textContent = isPublic
      ? 'Reader preview · ' + vault.progress + '. Nothing has been published.'
      : 'Only you see these files. Open a row to inspect the Markdown.';
    clearTimeout(copyTimer);
    copyID++;
    $('#copy-status').textContent = '';
    $('#manual-copy').hidden = true;
    paintNotes();
    if (updateURL) {
      for (const [key, value] of Object.entries(state)) url.searchParams.set(key, value);
      url.hash = 'vault';
      history.replaceState(history.state, '', url);
    }
  }
  for (const button of all('[data-choose]')) {
    button.onclick = () => {
      for (const [key, value] of Object.entries(state)) form.elements.namedItem(key).value = value;
      picker.showModal();
    };
  }
  form.onsubmit = event => {
    event.preventDefault();
    Object.assign(state, Object.fromEntries(new FormData(form)));
    picker.close();
    render();
    $('#vault').scrollIntoView({block:'start'});
    $('#vault-title').focus({preventScroll:true});
  };
  for (const button of all('[data-provider]')) {
    button.onclick = () => { state.ai = button.dataset.provider; render(); };
  }
  for (const button of all('[data-mode]')) {
    button.onclick = () => { state.mode = button.dataset.mode; render(); };
  }
  for (const button of all('[data-connect]')) {
    button.onclick = () => {
      const [name,, message] = providers[button.dataset.connect];
      $('#connection-title').textContent = name + ' setup preview';
      $('#explain').textContent = message;
      connection.showModal();
    };
  }
  for (const dialog of [picker, connection]) {
    dialog.onclick = event => {
      const box = dialog.getBoundingClientRect();
      if (event.target === dialog && (event.clientX < box.left || event.clientX > box.right ||
          event.clientY < box.top || event.clientY > box.bottom)) dialog.close();
    };
  }
  function promptFor(provider) {
    const vault = vaults[state.vault];
    const files = window.opeStarters[state.vault];
    const task = vault.prompt;
    const paths = files.map(note => '- ' + note.path).join('\n');
    const policy = state.mode === 'progress'
      ? 'Draft the first note as a self-contained public progress update for readers. Omit private details and links to the other notes.'
      : 'Keep all notes personal. Include a small private progress tracker in the first note.';
    const rules = 'Return exactly four Markdown drafts, each in its own code block with its path above it. Start every file with YAML front matter containing publish: false. Use WikiLinks between related private notes. Do not write to my vault or publish anything.';
    return provider === 'claude'
      ? '<goal>' + task + '</goal>\n<files>\n' + paths + '\n</files>\n<privacy>' + policy + '</privacy>\n<output>' + rules + '</output>'
      : [task, 'Use these four paths in my vault.', paths, policy, rules].join('\n\n');
  }
  for (const button of all('[data-copy]')) {
    button.onclick = async () => {
      const current = ++copyID;
      const text = promptFor(button.dataset.copy);
      const status = $('#copy-status');
      const manual = $('#manual-copy');
      clearTimeout(copyTimer);
      manual.hidden = true;
      try {
        await navigator.clipboard.writeText(text);
        if (current !== copyID) return;
        status.textContent = 'Copied for ' + providers[button.dataset.copy][0] + '. Paste it into your chat.';
        copyTimer = setTimeout(() => { status.textContent = ''; }, 3500);
      } catch {
        if (current !== copyID) return;
        manual.value = text;
        manual.hidden = false;
        manual.select();
        status.textContent = 'Press Ctrl+C or ⌘C to copy the selected prompt.';
      }
    };
  }
  render(false);
})();
