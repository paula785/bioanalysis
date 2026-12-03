import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';

async function accessible(page: Page) {
  const scan = await new AxeBuilder({ page }).analyze();
  expect(scan.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual(
    [],
  );
}

test('structure viewer loads on request and keeps its external fallback', async ({ page }) => {
  let chunks = 0;
  let structureRequests = 0;
  page.on('request', (request) => {
    if (request.url().includes('StructureViewer-')) chunks++;
  });
  await page.route('**/api/structure/pdb/**', (route) => {
    structureRequests++;
    return route.fulfill({
      status: 502,
      contentType: 'application/json',
      body: JSON.stringify({ code: 'structure_unavailable', message: 'Fixture offline' }),
    });
  });
  await page.goto('/gene-explorer');
  await expect(page.getByLabel('Catalog gene')).toBeVisible();
  expect(chunks).toBe(0);
  await page.getByText('Explore a reference protein structure', { exact: true }).click();
  await page.getByRole('button', { name: 'Load 3D reference' }).click();
  await expect(
    page.getByText('The reference structure is unavailable. Use the AlphaFold link below.', {
      exact: true,
    }),
  ).toBeVisible();
  expect(chunks).toBe(1);
  expect(structureRequests).toBe(1);
  await expect(page.getByRole('link', { name: 'Open AlphaFold viewer' })).toHaveAttribute(
    'href',
    'https://alphafold.ebi.ac.uk/entry/P68871',
  );
});

test('classification, stale results, navigation state, and export', async ({ page }) => {
  await page.goto('/analyze/classifier');
  await page.getByLabel('Start with an illustrative example').selectOption({ index: 1 });
  const input = page.getByRole('textbox', { name: 'DNA sequence', exact: true });
  const original = await input.inputValue();
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('Complete', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Class scores' })).toBeVisible();
  await accessible(page);
  await page.getByLabel('Inspect base').fill('25');
  await expect(page.getByText('Base 25:', { exact: false })).toBeVisible();
  const downloadEvent = page.waitForEvent('download');
  await page.getByRole('button', { name: 'JSON', exact: true }).click();
  const download = await downloadEvent;
  expect(JSON.parse(await readFile((await download.path())!, 'utf8')).predicted_class).toBe(
    'promoter',
  );
  await input.fill('ACGT'.repeat(30));
  await expect(
    page.getByText('Your inputs or settings have changed.', { exact: false }),
  ).toBeVisible();
  await page.getByRole('link', { name: 'About', exact: true }).click();
  await page.getByRole('link', { name: 'Analyze', exact: true }).click();
  await expect(input).toHaveValue('ACGT'.repeat(30));
  expect(original.length).toBeGreaterThan(20);
  await expect(page.getByRole('heading', { name: 'Class scores' })).toBeVisible();
});

test('FASTA record selection and explicit invalid-base replacement', async ({ page }) => {
  await page.goto('/analyze/classifier');
  await page.getByLabel('Upload sequence file').setInputFiles({
    name: 'records.fasta',
    mimeType: 'text/plain',
    buffer: Buffer.from('>first\n' + 'ATGC'.repeat(20) + '\n>second\n' + 'ACGT'.repeat(20) + 'Z12'),
  });
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  await accessible(page);
  await dialog.getByLabel('Record', { exact: true }).selectOption('1');
  await expect
    .poll(() => dialog.evaluate((element) => element.contains(document.activeElement)))
    .toBe(true);
  await dialog.getByRole('button', { name: 'Use selected record' }).click();
  const input = page.getByRole('textbox', { name: 'DNA sequence', exact: true });
  await expect(input).toHaveValue('ACGT'.repeat(20) + 'Z12');
  await expect(page.getByRole('button', { name: 'Run analysis', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Review invalid bases' }).click();
  await expect(page.getByRole('dialog')).toContainText('3 characters would become N');
  await page.getByRole('button', { name: 'Replace 3 characters with N' }).click();
  await expect(input).toHaveValue('ACGT'.repeat(20) + 'NNN');
  await expect(page.getByRole('button', { name: 'Run analysis', exact: true })).toBeEnabled();
});

test('resolver, explicit coding context, and unsupported deletion preserve inputs', async ({
  page,
}) => {
  await page.goto('/analyze/mutation');
  await page.getByLabel('Resolve a variant identifier').fill('rs334');
  await page.getByRole('button', { name: 'Resolve', exact: true }).click();
  const input = page.getByRole('textbox', { name: 'Reference DNA sequence', exact: true });
  await expect(input).toHaveValue(/^ATGGTG/);
  await expect(page.getByLabel('Position · 1-based')).toHaveValue('20');
  await expect(page.getByLabel('This is a continuous coding sequence')).not.toBeChecked();
  await page.getByLabel('This is a continuous coding sequence').check();
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('p.Glu7Val', { exact: true })).toBeVisible();
  await accessible(page);
  const preserved = await input.inputValue();
  await page.getByLabel('Resolve a variant identifier').fill('rs113993960');
  await page.getByRole('button', { name: 'Resolve', exact: true }).click();
  await expect(page.getByText('This record describes a deletion.', { exact: false })).toBeVisible();
  await expect(input).toHaveValue(preserved);
  await expect(page.getByText('Input annotation:', { exact: false })).toHaveCount(0);
});

test('an older lookup cannot overwrite a newer draft or lookup', async ({ page }) => {
  let finishOldLookup!: () => void;
  const oldLookup = new Promise<void>((resolve) => {
    finishOldLookup = resolve;
  });
  let markOldLookupStarted!: () => void;
  const oldLookupStarted = new Promise<void>((resolve) => {
    markOldLookupStarted = resolve;
  });
  await page.route('**/api/resolve/variant', async (route) => {
    const { identifier } = route.request().postDataJSON();
    if (identifier === 'rs1') {
      markOldLookupStarted();
      await oldLookup;
    }
    await route
      .fulfill({
        json: {
          rsid: identifier,
          is_resolved: true,
          supports_snv: true,
          flanking_sequence: (identifier === 'rs1' ? 'ACGT' : 'TGCA').repeat(10),
          target_position_in_seq: 3,
          alt_base: 'T',
          source: 'Test reference',
        },
      })
      .catch((error) => {
        if (identifier !== 'rs1') throw error;
      });
  });
  try {
    await page.goto('/analyze/mutation');
    const query = page.getByLabel('Resolve a variant identifier');
    const input = page.getByRole('textbox', { name: 'Reference DNA sequence', exact: true });
    await query.fill('rs1');
    await query.press('Enter');
    await oldLookupStarted;
    await input.fill('ACAC'.repeat(10));
    await query.fill('rs2');
    await query.press('Enter');
    await expect(input).toHaveValue('TGCA'.repeat(10));
    finishOldLookup();
    await expect(page.getByText(/rs2.*Genomic variant/)).toBeVisible();
    await expect(input).toHaveValue('TGCA'.repeat(10));
  } finally {
    finishOldLookup();
  }
});

test('generation produces downloadable FASTA', async ({ page }) => {
  await page.goto('/analyze/generator');
  await page.getByLabel('Number of sequences').fill('3');
  await page.getByLabel('Length per sequence').fill('200');
  await page.getByRole('button', { name: 'Generate sequences', exact: true }).click();
  await expect(page.getByText('SYN_PROM_03', { exact: true })).toBeVisible();
  await accessible(page);
  const event = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download FASTA' }).click();
  const file = await event;
  const fasta = await readFile((await file.path())!, 'utf8');
  expect(fasta.match(/^>/gm)).toHaveLength(3);
  expect(fasta).toContain('>SYN_PROM_01');
});

test('AMR separates gene hits and fragments', async ({ page }) => {
  await page.goto('/analyze/amr');
  await page.getByLabel('Start with an illustrative example').selectOption({ index: 1 });
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('fixture-AMR', { exact: true })).toBeVisible();
  await expect(page.getByRole('table', { name: 'Gene-level matches' })).toBeVisible();
  await expect(page.getByText('80% reference coverage', { exact: false }).first()).toBeVisible();
  await accessible(page);
});

test('VCF preserves alleles and renders hostile identifiers literally', async ({ page }) => {
  let dialogs = 0;
  page.on('dialog', async (dialog) => {
    dialogs++;
    await dialog.dismiss();
  });
  await page.goto('/analyze/vcf');
  const hostile = '<img/src=x/onerror=alert(1)>';
  const vcf = `#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n7\t117559590\tdeletion\tCTT\tC\t99\tPASS\tCLNSIG=Pathogenic\n1\t99999999\t${hostile}\tA\tG\t50\tPASS\t.`;
  await page.getByRole('textbox', { name: 'Variant records', exact: true }).fill(vcf);
  await page.getByRole('button', { name: 'Inspect VCF', exact: true }).click();
  await expect(page.getByRole('cell', { name: 'CTT → C', exact: true })).toBeVisible();
  await expect(page.getByText(hostile, { exact: true })).toBeVisible();
  await expect(page.locator('td img')).toHaveCount(0);
  await expect(page.getByRole('cell', { name: 'unsupported', exact: true })).toHaveCount(2);
  expect(dialogs).toBe(0);
  await accessible(page);
});

test('gene scanning links the selected table range to sequence inspection', async ({ page }) => {
  await page.goto('/gene-explorer');
  await expect(page.getByLabel('Catalog gene')).toBeVisible();
  await page.getByRole('button', { name: 'Scan landscape' }).click();
  await expect(
    page.getByRole('table', { name: 'Windows · select a range to inspect the sequence' }),
  ).toBeVisible();
  await page.getByRole('button', { name: '51–350', exact: true }).click();
  await expect(page.getByText('Bases 51–350', { exact: true })).toBeVisible();
  await accessible(page);
  await page.getByLabel('Stride · bp').fill('100');
  await expect(page.getByText('Settings changed.', { exact: false })).toBeVisible();
});

test('unavailable analysis preserves inputs and provides retry', async ({ page }) => {
  await page.route('**/api/classify', (route) =>
    route.fulfill({
      status: 503,
      contentType: 'application/json',
      body: JSON.stringify({
        code: 'model_unavailable',
        message: 'Classifier asset unavailable. Validate local assets.',
        request_id: 'fixture-request',
      }),
    }),
  );
  await page.goto('/analyze/classifier');
  const input = page.getByRole('textbox', { name: 'DNA sequence', exact: true });
  await input.fill('ATGC'.repeat(25));
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('Classifier asset unavailable.', { exact: false })).toBeVisible();
  await expect(input).toHaveValue('ATGC'.repeat(25));
  await expect(page.getByRole('button', { name: 'Retry analysis' })).toBeVisible();
});

test('multi-format GenBank/FASTQ import, composition bar, and any-size mutation codon numbering', async ({
  page,
}) => {
  await page.goto('/analyze/classifier');
  const longSeq = 'ATGCGTAACGGTTCC'.repeat(400); // 6,000 bp
  const gbk = [
    'LOCUS       LARGE_TEST   6000 bp    DNA     linear',
    'ORIGIN',
    `        1 ${longSeq}`,
    '//',
  ].join('\n');
  await page.getByLabel('Upload sequence file').setInputFiles({
    name: 'large.gbk',
    mimeType: 'text/plain',
    buffer: Buffer.from(gbk),
  });
  await expect(page.getByLabel('Sequence composition summary')).toBeVisible();
  await expect(page.getByText('Top 3-mers')).toBeVisible();
  await expect(page.getByText('Active window: 1–5,000 bp')).toBeVisible();
  const runClassify = page.getByRole('button', { name: 'Run analysis', exact: true });
  await expect(runClassify).toBeEnabled();
  await runClassify.click();
  await expect(page.getByRole('heading', { name: 'Class scores' })).toBeVisible();
  await page.getByRole('button', { name: 'Crop to window' }).click();
  await expect(page.getByText('5,000 bp', { exact: false }).first()).toBeVisible();

  await page.goto('/analyze/mutation');
  // 1990 * 3 = 5970 bp prefix + 24 bp HBB codon block -> base 5990 (codon 1997) GAG -> GTG (p.Glu1997Val)
  const longCoding = 'ATG'.repeat(1990) + 'ATGGTGCACCTGACTCCTGAGGAG';
  const fastq = `@long_coding\n${longCoding}\n+\n${'I'.repeat(longCoding.length)}\n`;
  await page.getByLabel('Upload sequence file').setInputFiles({
    name: 'coding.fastq',
    mimeType: 'text/plain',
    buffer: Buffer.from(fastq),
  });
  await page.getByLabel('Position · 1-based').fill('5990');
  await page.getByLabel('This is a continuous coding sequence').check();
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('p.Glu1997Val', { exact: true })).toBeVisible();
  await accessible(page);
});

for (const width of [390, 768, 1440]) {
  for (const theme of ['light', 'dark']) {
    test(`accessible layout at ${width}px in ${theme} mode`, async ({ page }) => {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto('/analyze/classifier');
      if (theme === 'dark') await page.getByRole('button', { name: 'Switch to dark mode' }).click();
      await expect(page.getByRole('heading', { name: 'Explore your sequence.' })).toBeVisible();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth),
      ).toBe(false);
      await accessible(page);
      if (width < 800) {
        await page.getByRole('button', { name: 'Open navigation' }).click();
        await expect(page.getByRole('dialog')).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(page.getByRole('dialog')).toHaveCount(0);
      }
      const folder = path.resolve('..', 'artifacts', 'ui');
      await mkdir(folder, { recursive: true });
      await page.screenshot({
        path: path.join(folder, `studio-${width}-${theme}.png`),
        fullPage: true,
      });
      for (const route of [
        '/',
        '/analyze/mutation',
        '/analyze/generator',
        '/analyze/amr',
        '/analyze/vcf',
        '/gene-explorer',
        '/methods',
        '/about',
      ]) {
        await page.goto(route);
        await expect(page.getByRole('main').getByRole('heading', { level: 1 })).toBeVisible();
        if (route === '/gene-explorer') await expect(page.getByLabel('Catalog gene')).toBeVisible();
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth),
          route,
        ).toBe(false);
        await accessible(page);
        if (route === '/' || route === '/gene-explorer')
          await page.screenshot({
            path: path.join(
              folder,
              `${route === '/' ? 'overview' : 'explorer'}-${width}-${theme}.png`,
            ),
            fullPage: true,
          });
      }
    });
  }
}

test('floating AI chat window streams RAG-cited answers and persists across navigation', async ({
  page,
}) => {
  await page.route('**/api/chat/status', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        configured: true,
        provider: 'generativelanguage.googleapis.com',
        model: 'gemini-3.5-flash-lite',
        rag_documents: 39,
        message: 'Ready with gemini-3.5-flash-lite and 39 local genomics RAG passages.',
      }),
    }),
  );

  let seenContextModule = '';
  await page.route('**/api/chat/stream', async (route) => {
    const body = route.request().postDataJSON() as {
      context?: { active_module?: string };
      include_context?: boolean;
    };
    seenContextModule = body.context?.active_module || '';
    const sse = [
      `event: meta\ndata: ${JSON.stringify({
        model: 'gemini-3.5-flash-lite',
        used_context: Boolean(body.include_context),
        citations: [
          {
            id: 'motif:MA0108.2',
            title: 'JASPAR MA0108.2: TBP (TATAAAA)',
            category: 'TF Motif',
            source: 'JASPAR 2024 CORE (MA0108.2)',
            snippet: 'Core promoter transcription initiation factor binding TATAAAA.',
            score: 0.91,
          },
        ],
      })}\n\n`,
      `event: delta\ndata: ${JSON.stringify({ content: 'This sequence contains a **TATA-box** bound by TBP [1].' })}\n\n`,
      `event: done\ndata: ${JSON.stringify({ finish_reason: 'stop' })}\n\n`,
    ].join('');
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sse,
    });
  });

  await page.goto('/analyze/classifier');
  await page.getByLabel('Start with an illustrative example').selectOption({ index: 1 });
  await page.getByRole('button', { name: 'Run analysis', exact: true }).click();
  await expect(page.getByText('Complete', { exact: true })).toBeVisible();

  await page.getByRole('button', { name: 'Open GenomeLens AI Assistant' }).click();
  const chatDialog = page.getByRole('dialog', { name: 'GenomeLens AI Research Assistant' });
  await expect(chatDialog).toBeVisible();
  await expect(chatDialog).toContainText('Sequence classifier · promoter');

  await chatDialog.getByRole('button', { name: /Explain why this sequence/i }).click();
  await expect(chatDialog).toContainText('TATA-box');
  expect(seenContextModule).toBe('Sequence classifier');

  await chatDialog.getByText('Sources (1)', { exact: true }).click();
  await expect(chatDialog).toContainText('JASPAR MA0108.2: TBP (TATAAAA)');
  await accessible(page);

  await page.getByRole('button', { name: 'Switch to dark mode' }).click();
  await accessible(page);

  await page.getByRole('link', { name: 'About', exact: true }).click();
  await expect(chatDialog).toContainText('TATA-box');

  await chatDialog.getByRole('button', { name: 'Clear chat' }).click();
  await expect(chatDialog.getByText('Suggested prompts')).toBeVisible();
});
