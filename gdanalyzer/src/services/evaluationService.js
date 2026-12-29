import api from './api';

export const evaluationService = {
  getSampleTranscript: async () => {
    return api.get('/evaluation/sample-transcript');
  },

  transcribeText: async (transcriptText) => {
    const formData = new FormData();
    formData.append('transcript_text', transcriptText);
    return api.post('/evaluation/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  transcribeAudioFile: async (file, modelSize = 'base') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('model_size', modelSize);
    return api.post('/evaluation/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  evaluateSpeakers: async (segments, slotSeconds = 120, fixedSlots = false) => {
    return api.post('/evaluation/speakers', { segments, slot_seconds: slotSeconds, fixed_slots: fixedSlots });
  },

  evaluateSpeechQuality: async (segments, speaker = null, slotSeconds = 120, fixedSlots = false) => {
    return api.post('/evaluation/speech-quality', {
      segments,
      speaker,
      slot_seconds: slotSeconds,
      fixed_slots: fixedSlots,
    });
  },

  evaluateContent: async (topic, segments, relevantThreshold = 0.45, borderlineThreshold = 0.3) => {
    return api.post('/evaluation/content', {
      topic,
      segments,
      relevant_threshold: relevantThreshold,
      borderline_threshold: borderlineThreshold,
    });
  },

  evaluateSentiment: async (segments) => {
    return api.post('/evaluation/sentiment', { segments });
  },

  getVisualStatus: async () => {
    return api.get('/evaluation/visual/status');
  },

  evaluateVisual: async (payload = {}) => {
    return api.post('/evaluation/visual', payload);
  },

  computeScores: async (payload) => {
    return api.post('/evaluation/score', payload);
  },

  runCompleteEvaluation: async (payload) => {
    return api.post('/evaluation/run', payload);
  },
};
