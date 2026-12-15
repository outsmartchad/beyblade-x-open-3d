# Help improve the collection

Start in [the archive](https://321goshoot.app/3d/), [Combo Studio](https://321goshoot.app/3d/studio/) or the [Hugging Face dataset](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d). You can contribute without installing Blender.

## Report a missing or inaccurate part

[Open a part report](https://github.com/outsmartchad/beyblade-x-open-3d/issues/new?template=part.md). Give the release code, region, part type and a link to the exact model if one exists. Include the slug for a specific edition. A photo from the side is often the best way to show a missing bevel. A top view helps distinguish the outline. Share only material you have permission to publish and remove location metadata.

For CX, specify the affected layer. If a split pair is wrong, include both slugs and the stock build code from [the release index](studio/stock.json). For regional releases, include the local name and product code so we can distinguish reissues from new geometry.

For measured weights, include the individual part, mass in grams, scale resolution and number of samples. State whether the ratchet is integrated. For height, describe the two surfaces you measured between. Flag estimates clearly. Please leave uncertain identities open for review.

## Share a build or an integration

Select your parts, choose **Share** and paste the link into a [community post](https://github.com/outsmartchad/beyblade-x-open-3d/issues/new?template=showcase.md). A link can include your custom masses. Review it before posting. Tell us what to look for or how to try your tool. The [assembly engine](studio) and [MCP server](mcp) include integration examples.

## Send a change

1. Create a branch. Keep geometry, search labels and documentation changes focused.
2. Keep existing slugs and paths stable. Add a former code to `aliases` in [the catalog index](scripts/catalog-index.json) when necessary. Verify that the code resolves to the intended edition.
3. For new geometry include a matching GLB and USDZ pair in meters, Y up. Use original neutral geometry with no embedded artwork. Add the part's fit data to [the Studio index](studio/parts.json). Document how the dimensions and mass were obtained.
4. Run `python3 scripts/build_manifest.py` for a catalog change and `python3 scripts/validate.py` from the root. For assembly or agent changes, [run the MCP tests](mcp#build-and-test). Include the result and any checks you could not run.
5. Open a pull request describing the change and its source. Include before and after views for geometry. Keep credentials, private records and app-only photo editions out of the submission.

Contribute code under [MIT](LICENSE) and original geometry under [CC BY 4.0](LICENSE-ASSETS). When sharing a modified assembly, [credit the collection](README.md#license-and-credit) and describe what changed.
