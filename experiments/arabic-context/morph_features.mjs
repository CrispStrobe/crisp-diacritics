import { alphabet,dimensions as narrow,neuralFeatures } from "./neural_features.mjs";
const {A,E,K}=narrow;
const W=7,S=16,H=32,C=64;
// No dictionary labels or reference marks. Conservative surface cues only.
// Each potential proclitic/suffix is a feature, not a claimed segmentation.
const pre=/^[وف]?(?:من|عن|في|على|إلى|حتى|لدى|عند|مع|بين|قبل|بعد|دون|حول)$/u;
const governing=/^[وف]?(?:إن|أن|كأن|لكن|ليت|لعل|لا)$/u;
const verbCue=/^[وف]?(?:كان|كانت|ليس|ليست|صار|أصبح|أمسى|ظل|بات|مازال)$/u;
const subjunctive=/^[وف]?(?:لن|أن|كي|حتى|إذن)$/u;
const jussive=/^[وف]?(?:لم|لما|لا|إن)$/u;
const demonstrative=/^[وف]?(?:هذا|هذه|هذان|هاتان|هؤلاء|ذلك|تلك|أولئك)$/u;
const relative=/^[وف]?(?:الذي|التي|اللذان|اللتان|الذين|اللاتي|اللواتي|من|ما)$/u;
const pronoun=/^(?:أنا|نحن|أنت|أنتم|هو|هي|هما|هم|هن)$/u;
export function morphWord(word=""){
  const ids=[...word].map(c=>{const i=alphabet.indexOf(c);return i<0?1:i+2});
  // Preserve all characters up to sixteen; longer tokens retain both ends.
  return ids.length<=S?[...ids,...Array(S-ids.length).fill(0)]:[...ids.slice(0,S/2),...ids.slice(-S/2)];
}
export function morphCues(w=""){
  return [
    Number(!w),Number(pre.test(w)),Number(governing.test(w)),Number(verbCue.test(w)),
    Number(subjunctive.test(w)),Number(jussive.test(w)),Number(demonstrative.test(w)),
    Number(relative.test(w)),Number(pronoun.test(w)),
    Number(/^[وف]?(?:بال|كال|لل|ال)/u.test(w)),Number(/^[وف]?[بكل]/u.test(w)),
    Number(/^[وف]?[ينتأ]/u.test(w)),Number(/(?:ان|ين)$/u.test(w)),
    Number(/(?:ون|ين|ات)$/u.test(w)),Number(/(?:هما|هم|هن|كما|كم|كن|نا|ها|ه|ي|ك)$/u.test(w)),
    Number(/[ةى]$/u.test(w)),Math.min(w.length,16)/16
  ];
}
const Z=narrow.Z+W*17;
export const morphDimensions={A,W,S,E,H,C,K,Z};
export function morphFeatures(row,i,base){
  const words=Array.from({length:W},(_,j)=>row[i+j-3]?.w??"");
  const x=words.flatMap(morphWord),z=[...neuralFeatures(row,i,base).z,...words.flatMap(morphCues)];
  if(x.length!==W*S||z.length!==Z)throw Error("Morphology dimensions");
  return {x,z};
}
