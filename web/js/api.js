/**
 * GenomeLens API Client
 * Clean async fetch wrapper for all FastAPI biological inference endpoints.
 */

const API_BASE = '/api';

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const defaultHeaders = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };

  const response = await fetch(url, {
    ...options,
    headers: {
      ...defaultHeaders,
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    let errorDetail = `HTTP ${response.status}: ${response.statusText}`;
    try {
      const errJson = await response.json();
      if (errJson.detail) {
        errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      }
    } catch (_) {}
    throw new Error(errorDetail);
  }

  return await response.json();
}

export const GenomeLensAPI = {
  // Health & metadata
  async getHealth() {
    return request('/health');
  },

  async getExamples() {
    return request('/examples');
  },

  async getModelCard() {
    return request('/model-card');
  },

  async getDiseases() {
    return request('/diseases');
  },

  async validate(sequence) {
    return request('/validate', {
      method: 'POST',
      body: JSON.stringify({ sequence }),
    });
  },

  // Module 1: Sequence Classifier & Saliency
  async classify(sequence, computeSaliency = true) {
    return request('/classify', {
      method: 'POST',
      body: JSON.stringify({ sequence, compute_saliency: computeSaliency }),
    });
  },

  // Module 1: Sliding Window Scanner
  async scanLandscape(sequence, windowSize = 300, stride = 50) {
    return request('/scan', {
      method: 'POST',
      body: JSON.stringify({ sequence, window_size: windowSize, stride }),
    });
  },

  // Module 2: Mutation Effect Predictor
  async predictMutation(referenceSequence, position, alternateBase) {
    return request('/mutation', {
      method: 'POST',
      body: JSON.stringify({
        reference_sequence: referenceSequence,
        position: parseInt(position, 10),
        alternate_base: alternateBase.toUpperCase(),
      }),
    });
  },

  // Module 3: Generative DNA Engine
  async generatePromoters(count = 5, length = 300, seedKmer = null) {
    return request('/generate', {
      method: 'POST',
      body: JSON.stringify({
        count: parseInt(count, 10),
        length: parseInt(length, 10),
        seed_kmer: seedKmer && seedKmer.trim() ? seedKmer.trim().toUpperCase() : null,
      }),
    });
  },

  // Module 4: AMR Resistance Detector
  async scanAmr(sequence, minIdentity = 70.0, checkReverseStrand = true) {
    return request('/amr', {
      method: 'POST',
      body: JSON.stringify({
        sequence,
        min_identity: parseFloat(minIdentity),
        check_reverse_strand: Boolean(checkReverseStrand),
      }),
    });
  },

  // Clinical Multi-Omics Resolver
  async resolveVariant(identifier) {
    return request('/resolve/variant', {
      method: 'POST',
      body: JSON.stringify({ identifier }),
    });
  },

  // 3D AlphaFold Structure Metadata
  async getStructure(uniprotId) {
    return request(`/structure/${uniprotId}`);
  },

  // Whole Human Genome & VCF Batch
  async batchVcf(vcfText) {
    return request('/vcf/batch', {
      method: 'POST',
      body: JSON.stringify({ vcf_text: vcfText }),
    });
  },

  async getGenes() {
    return request('/genes');
  },

  async getGene(symbol) {
    return request(`/genes/${symbol}`);
  },

  async getGenomeInfo() {
    return request('/genome/info');
  },
};

