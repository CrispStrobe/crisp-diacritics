import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { unpackCase } from "./case_io.mjs";
import { unpackArticle } from "./article_model.mjs";
import { chainTrial } from "./chain.mjs";
import { caseTrial } from "./case_model.mjs";
import { restore } from "./restore_model.mjs";
import { prosePredictions } from "./font_model.mjs";

// A real-model integration check, separate from the fast synthetic suite.
if(process.argv.length!==4)throw Error("Expected ARTICLE_MODEL CASE_MODEL");
const article=readFileSync(process.argv[2]),blob=readFileSync(process.argv[3]);
const {w,policy}=unpackCase(blob,article);
const damaged=Buffer.from(blob);damaged[damaged.length-15]^=1;
assert.throws(()=>unpackCase(damaged,article));
assert.throws(()=>unpackCase(blob,Buffer.alloc(10)));
const prior=chainTrial(unpackArticle(article).prior,{reportingOnly:true});
const model=caseTrial(prior,w,policy.mode,policy.threshold);
const source="English \r\nحدثنا عبد الله بن زيد، قال: العلم نور.\nعِلْمٌ / 123\tالعلم\n";
const result=restore(source,prosePredictions,model);
assert.equal(source.replace(/[ً-ْٰ]/gu,""),result.replace(/[ً-ْٰ]/gu,""));
assert.ok(result.includes("عِلْمٌ / 123")&&result.includes("English \r\n")&&result.includes("\t"));
assert.equal(restore(source,prosePredictions,model),result);
console.log("Real-model preservation, deterministic export and corruption guards passed");
