import { chromium } from '@playwright/test';
import { mkdtemp, writeFile, mkdir, readdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { resolve, join } from 'node:path';
import { spawnSync } from 'node:child_process';

const root = resolve(import.meta.dirname, '../../..');
const frames = process.env.DEMO_FRAMES || await mkdtemp(join(tmpdir(), 'campus-demo-'));
const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const base = process.env.DEMO_URL || 'http://127.0.0.1:5173';
const shots = join(root, 'screenshots');
await mkdir(shots, { recursive: true });
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
async function caption(title, body) {
  await page.evaluate(({title, body}) => {
    let box = document.getElementById('demo-caption');
    if (!box) {
      box = document.createElement('div');
      box.id = 'demo-caption';
      Object.assign(box.style, { position:'fixed', bottom:'18px', left:'250px', right:'28px', zIndex:'99999',
        background:'#193a2b', color:'white', borderRadius:'12px', padding:'16px 22px',
        font:'16px Arial, sans-serif', boxShadow:'0 4px 20px #0004', pointerEvents:'none' });
      document.body.append(box);
    }
    const h = document.createElement('strong'); h.textContent = title;
    const p = document.createElement('div'); p.style.marginTop = '6px'; p.textContent = body;
    box.replaceChildren(h,p);
  }, {title,body});
}
async function cleanShot(name) {
  await page.locator('#demo-caption').evaluateAll(els => els.forEach(el => el.remove()));
  await page.screenshot({path:join(shots,name), animations:'disabled'});
}
const phases = [
  ['01 · Campus', 'Un espace pour organiser les cours, les séances et les supports.', async () => {
    await page.goto(base); await page.getByRole('heading', {name:'Mes cours.'}).waitFor();
    await cleanShot('mes-cours.png');
  }],
  ['02 · Créer un cours', 'Le nom identifie la matière. Le code et la description sont facultatifs.', async () => {
    await page.getByRole('button',{name:'Ajouter un cours'}).first().click();
    await page.getByLabel('Nom du cours').fill('Projet Web-App');
    await page.getByLabel('Code du cours').fill('WEB101');
    await page.getByLabel('Description').fill('Architecture des applications web.');
    await page.getByRole('button',{name:'Créer le cours'}).click();
  }],
  ['03 · Ouvrir le détail', 'Chaque cours regroupe ses séances et ses documents.', async () => {
    await page.getByRole('button',{name:'Projet Web-App',exact:true}).click();
  }],
  ['04 · Ajouter une séance', 'Une séance contient un sujet, une date, une durée et des notes.', async () => {
    await page.getByRole('button',{name:'＋ Ajouter',exact:true}).click();
    await page.getByLabel('Sujet').fill('Modélisation du domaine');
    await page.getByLabel('Date et heure').fill('2026-11-22T10:00');
    await page.getByLabel('Durée (minutes)').fill('90');
    await page.getByLabel('Notes').fill('Relations entre les entités.');
    await page.getByRole('button',{name:'Enregistrer'}).click();
    await page.getByText('Modélisation du domaine').waitFor();
  }],
  ['05 · Déposer un support', 'Le PDF est associé au cours et peut être ouvert depuis la liste.', async () => {
    const pdfPage = await browser.newPage();
    await pdfPage.setContent('<h1>Architecture Web-App</h1><p>Support de démonstration Campus.</p>');
    const pdf = await pdfPage.pdf(); await pdfPage.close();
    await page.locator('input[type=file]').setInputFiles({name:'support-web.pdf',mimeType:'application/pdf',buffer:pdf});
    await page.getByText('support-web.pdf').waitFor();
  }],
  ['06 · Tableau des séances', 'AG Grid permet de trier et filtrer les séances du cours.', async () => {
    await cleanShot('detail-cours.png');
    await page.getByText('Sujet',{exact:true}).click();
  }],
  ['07 · Statistiques', 'Les durées enregistrées sont agrégées par cours.', async () => {
    await page.getByRole('button',{name:'Statistiques'}).click();
    await page.locator('.highcharts-series path').first().waitFor();
    await page.waitForTimeout(1500);
    await cleanShot('statistiques.png');
  }],
  ['08 · Répartition du temps', 'Highcharts présente la part de chaque matière dans le temps total.', async () => {
    await page.locator('.highcharts-series path').first().hover({ force: true });
  }],
  ['09 · Architecture', 'React communique avec FastAPI. SQLAlchemy relie les cours à PostgreSQL. Le service de statistiques agrège les séances.', async () => {}]
];
const entries = process.env.DEMO_FRAMES ? (await readdir(frames)).filter(f => f.endsWith('.jpg')).sort().map(f => join(frames,f)) : [];
if (process.env.DEMO_FRAMES) await page.goto(base);
try {
  for (const [title, body, action] of (process.env.DEMO_FRAMES ? phases.slice(6) : phases)) {
    await action(); await caption(title, body);
    const end = Date.now() + 20000;
    while (Date.now() < end) {
      const file = join(frames, String(entries.length).padStart(5,'0')+'.jpg');
      const start = Date.now();
      await page.screenshot({path:file, type:'jpeg', quality:82});
      entries.push(file);
      await pause(Math.max(0, 1000 - (Date.now()-start)));
    }
  }
} finally { await browser.close(); }
const list = join(frames,'frames.txt');
await writeFile(list, entries.map(file => "file '" + file + "'\nduration 1").join('\n') + "\nfile '" + entries.at(-1) + "'\n");
if (!process.env.FFMPEG) throw new Error('Définir FFMPEG vers un exécutable ffmpeg pour encoder les images.');
const result = spawnSync(process.env.FFMPEG, ['-y','-loglevel','error','-f','concat','-safe','0','-i',list,
  '-vf','fps=24,scale=1280:800,format=yuv420p','-t','180','-c:v','libx264','-preset','fast','-crf','25','-movflags','+faststart',join(root,'video.mp4')], {stdio:'inherit'});
if (result.status !== 0) throw new Error('Encodage vidéo échoué.');
console.log('Vidéo et captures créées. Images temporaires : '+frames);
