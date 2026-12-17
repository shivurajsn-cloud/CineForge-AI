# LTX 2B integration preflight

Candidate: ltxv-2b-0.9.6-distilled. Upstream lists a matching ComfyUI example; the newer 0.9.8 2B variant has no recommended ComfyUI workflow in its model table.

- Model card: https://huggingface.co/Lightricks/LTX-Video
- Workflow reference: https://github.com/Lightricks/ComfyUI-LTXVideo/blob/master/example_workflows/low_level/ltxvideo-i2v-distilled.json
- Model license: https://huggingface.co/Lightricks/LTX-Video/blob/main/LTX-Video-Open-Weights-License-0.X.txt

Before activation:
1. Review model license and dependency licenses for intended use and distribution.
2. Pin upstream revisions; inspect the actual workflow and export API-format JSON. Do not place unreviewed graphs in the active workflows directory.
3. Identify exact checkpoint and text encoder files from the graph; verify revision, size, hash and disk capacity before any opt-in download.
4. Inspect node implementations and inventory; validate inputs and connections.
5. Test a short local clip on T4 with compatible precision, no optional FP8 kernels, and record peak memory and output metadata. Proposed initial dimensions 512 x 320, 17 frames are experimental, not a verified preset.
6. Enable submission only after review and runtime validation.

No workflow imported, weights downloaded, license approval or T4 compatibility claimed. No paid service required by this plan.
