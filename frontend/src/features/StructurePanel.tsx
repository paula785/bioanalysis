import { lazy, Suspense, useState } from 'react';
import { ArrowUpRight, Box, LoaderCircle } from 'lucide-react';
import styles from './studio.module.css';

const StructureViewer = lazy(() => import('./StructureViewer'));

export function StructurePanel({ accession, gene }: { accession: string; gene: string }) {
  const [load, setLoad] = useState(false);
  return (
    <details>
      <summary>Explore a reference protein structure</summary>
      <p className={styles.formNote}>
        AlphaFold reference model for {gene} ({accession}). This view does not simulate the
        alternate variant. Loading contacts the AlphaFold database.
      </p>
      {load ? (
        <Suspense
          fallback={
            <div className={styles.status}>
              <LoaderCircle size={16} className="spinner" /> Loading viewer…
            </div>
          }
        >
          <StructureViewer accession={accession} />
        </Suspense>
      ) : (
        <button type="button" className="button secondary small" onClick={() => setLoad(true)}>
          <Box size={14} /> Load 3D reference
        </button>
      )}
      <p>
        <a
          href={`https://alphafold.ebi.ac.uk/entry/${accession}`}
          target="_blank"
          rel="noreferrer"
          className="button quiet small"
        >
          Open AlphaFold viewer <ArrowUpRight size={12} />
        </a>
      </p>
    </details>
  );
}
