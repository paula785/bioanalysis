import { useEffect, useRef, useState } from 'react';
import * as mol from '3dmol';
import { Notice } from '../components/ui';
import styles from './studio.module.css';

export default function StructureViewer({ accession }: { accession: string }) {
  const element = useRef<HTMLDivElement>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    let dispose = () => {};
    async function render() {
      try {
        const response = await fetch(`/api/structure/pdb/${encodeURIComponent(accession)}`, {
          signal: controller.signal,
        });
        if (!response.ok)
          throw new Error('The reference structure is unavailable. Use the AlphaFold link below.');
        const pdb = await response.text();
        if (controller.signal.aborted || !element.current) return;
        const viewer = mol.createViewer(element.current, { backgroundColor: '#f1f5f8' });
        viewer.addModel(pdb, 'pdb');
        viewer.setStyle({}, { cartoon: { color: 'spectrum' } });
        viewer.zoomTo();
        viewer.render();
        const observer = new ResizeObserver(() => {
          viewer.resize();
          viewer.render();
        });
        observer.observe(element.current);
        dispose = () => {
          observer.disconnect();
          viewer.clear();
        };
        setLoading(false);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : '3D rendering is unavailable. Use the AlphaFold link below.',
          );
          setLoading(false);
        }
      }
    }
    void render();
    return () => {
      controller.abort();
      dispose();
    };
  }, [accession]);
  return (
    <>
      {loading && (
        <p role="status" className={styles.formNote}>
          Fetching the reference structure…
        </p>
      )}
      {error && <Notice error>{error}</Notice>}
      <div
        ref={element}
        className={styles.structure}
        role="img"
        aria-label={`Interactive reference structure for UniProt ${accession}. An accessible external viewer link follows.`}
      />
    </>
  );
}
