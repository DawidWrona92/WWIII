'use strict';
// AW-23: Faction-independent AI personalities and competence levels.
// Competence alters decision cadence/budget and support discipline — NEVER rule legality.
const PERSONALITIES = Object.freeze({
  balanced: Object.freeze({ id: 'balanced', aggression: 50, reserveBufferRp: 0, orderCapDelta: 0 }),
  aggressive: Object.freeze({ id: 'aggressive', aggression: 85, reserveBufferRp: 0, orderCapDelta: 1 }),
  defensive: Object.freeze({ id: 'defensive', aggression: 20, reserveBufferRp: 120, orderCapDelta: 0 })
});

const COMPETENCES = Object.freeze({
  novice: Object.freeze({ id: 'novice', maxOrdersPerTick: 2, decisionCadenceS: 15, useSupport: false, useRepairs: false }),
  standard: Object.freeze({ id: 'standard', maxOrdersPerTick: 4, decisionCadenceS: 10, useSupport: true, useRepairs: true }),
  commander: Object.freeze({ id: 'commander', maxOrdersPerTick: 6, decisionCadenceS: 5, useSupport: true, useRepairs: true })
});

module.exports = { PERSONALITIES, COMPETENCES };
