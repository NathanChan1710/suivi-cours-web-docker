import { test, expect } from '@playwright/test';

test('create a course and show its sessions and statistics', async ({ page }) => {
  const courses = [];
  await page.route('**/api/**', async route => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    let data;
    if (path === '/api/courses' && req.method() === 'POST') {
      data = { id: 1, ...req.postDataJSON(), sessions: [], documents: [] };
      courses.push(data);
    } else if (path === '/api/courses/1/sessions' && req.method() === 'POST') {
      data = { id: 1, ...req.postDataJSON() };
      courses[0].sessions.push(data);
    } else if (path === '/api/courses') {
      data = courses;
    } else if (path === '/api/stats') {
      data = { total_courses: 1, total_sessions: 1, total_minutes: 90,
        courses: [{ course_id: 1, title: 'Maths', session_count: 1, total_minutes: 90 }] };
    }
    await route.fulfill({ json: data ?? {}, status: data ? 200 : 404 });
  });
  await page.goto('/');
  await page.getByRole('button', { name: 'Ajouter un cours' }).first().click();
  await page.getByLabel('Nom du cours').fill('Maths');
  await page.getByRole('button', { name: 'Créer le cours' }).click();
  await page.getByRole('button', { name: 'Ouvrir le détail de Maths' }).click();
  await page.getByRole('button', { name: '＋ Ajouter', exact: true }).click();
  await page.getByLabel('Sujet').fill('Algèbre');
  await page.getByLabel('Date et heure').fill('2026-11-22T10:00');
  await page.getByLabel('Durée (minutes)').fill('90');
  await page.getByRole('button', { name: 'Enregistrer' }).click();
  await expect(page.getByText('Algèbre')).toBeVisible();
  await page.getByRole('button', { name: 'Statistiques' }).click();
  await expect(page.getByText('Répartition du temps par cours')).toBeVisible();
});
