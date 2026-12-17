// Fixture pages come from real route tests; assets served from the repository.
const {spawn, spawnSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'cartarch-browser-'));
const python = process.env.PYTHON || 'python';
const port = process.env.AUDIT_BROWSER_PORT || '5582';
const env = {...process.env, AUDIT_BROWSER_FIXTURES: directory, RATING_BROWSER_FIXTURES: path.join(directory, 'ratings.html'), DECK_RATING_BROWSER_FIXTURES: path.join(directory, 'deck-ratings.html'), AUDIT_BROWSER_URL: `http://127.0.0.1:${port}`};
let server;
(async () => {
  const seeded = spawnSync(python, ['-m','pytest','-q','tests/test_momir.py::test_momir_pages_render','tests/test_commander_v5_completeness.py::test_preview_evidence_states','tests/test_commander_v5_integration.py::test_modes_preserve_data_and_render','tests/test_audit_regressions.py::test_printing_modal_renders_hover_fallback','tests/test_game_new_deck_picker.py::test_setup_selection_browser_fixture','tests/test_commander_art.py::test_phone_backgrounds_only_request_art_crops','tests/test_playgroup_ratings.py::test_page_replays_chronologically_and_updates_after_result_edit','tests/test_playgroup_ratings.py::test_decks_replay_full_pods_without_merging_pilots_or_unknown_decks'], {env, stdio:'inherit'});
  if (seeded.status !== 0) throw Error('Browser fixture rendering failed');
  const tablet = spawnSync(python, ['-m','pytest','-q','tests/test_commander_art.py::test_tracker_page_carries_both_partners_fallbacks','tests/test_token_faces.py::test_search_finds_back_face_without_counting_same_named_faces_twice','tests/test_token_faces.py::test_deck_counts_either_face_and_warns_about_shared_physical_stock'], {env, stdio:'inherit'});
  if (tablet.status !== 0) throw Error('Tablet commander fixture rendering failed');
  const setup = spawnSync(process.execPath, ['tests/browser/game-setup.cjs', path.join(directory, 'game-setup.html')], {env, stdio:'inherit'});
  if (setup.status !== 0) throw Error('Game setup regressions failed');
  fs.symlinkSync(path.resolve('app/static'), path.join(directory,'static'));
  server = spawn(python, ['-m','http.server',port,'--bind','127.0.0.1','--directory',directory], {stdio:'ignore'});
  let ready = false;
  for (let i=0;i<100;i++) {
    try { if ((await fetch(env.AUDIT_BROWSER_URL + '/deck.html')).ok) { ready=true; break; } } catch {}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  if (!ready) throw Error('Fixture server did not start');
  for (const browser of ['chromium','firefox']) {
    const momir = spawnSync(process.execPath,['tests/browser/momir.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (momir.status !== 0) throw Error(`${browser} Momir regressions failed`);
    const result = spawnSync(process.execPath,['tests/browser/audit-regressions.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (result.status !== 0) throw Error(`${browser} audit regressions failed`);
    const commander = spawnSync(process.execPath,['tests/browser/commander-preview.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (commander.status !== 0) throw Error(`${browser} commander preview regressions failed`);
    const art = spawnSync(process.execPath,['tests/browser/commander-art.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (art.status !== 0) throw Error(`${browser} commander art regressions failed`);
    const tokens = spawnSync(process.execPath,['tests/browser/token-faces.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (tokens.status !== 0) throw Error(`${browser} token face regressions failed`);
    const ratings = spawnSync(process.execPath,['tests/browser/playgroup-ratings.cjs'], {env:{...env,BROWSER:browser},stdio:'inherit'});
    if (ratings.status !== 0) throw Error(`${browser} ratings regressions failed`);
  }
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>{
  server?.kill('SIGTERM'); fs.rmSync(directory,{recursive:true,force:true});
});
