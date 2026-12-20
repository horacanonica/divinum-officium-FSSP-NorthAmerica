# Ascension notice fix: exact CI evidence

Diff of the twelve published report archives from runs 47719369125 and 48218388944. Verified all ZIP SHA-256 values returned by the Actions API. Report records are keyed by their exact `ORDO`, `TEXT`, or `TEXT-RANK-SEPARATOR` line, with both full payload lines compared; report ZIP hashes and report ordering are not themselves liturgical comparisons.

| Shard | Migration artifact ID | Fix artifact ID | Migration ZIP SHA-256 | Fix ZIP SHA-256 |
|---:|---:|---:|---|---|
| 0 | 16019162790 | 16247078148 | `93f507c0d1251508467bb1286a50f6632179853c4cf3f9eedacad6c2054f933b` | `7e4b0e2f5e69f9885967d122128af78da8f73f20b5894cb764f4bc74e52b9d27` |
| 1 | 16020370196 | 16245994684 | `1f63362a99b2ec57ee72347bb711273409230167bf4b7c03b2899a3d3f36f6b9` | `4bbdf48c33cba5226a4b4f6fb77b0019a295cbec91f328f45d2d131b851c0056` |
| 2 | 16020326199 | 16247308607 | `187a155c9be3f10dc71a90995e2db127814a1908e410e554d16f4ea775f3824a` | `7b5671fa801b6eec6ce8b3c2d18675d69d5d094bb471a9ce7aab047b1852fe65` |
| 3 | 16019183499 | 16247456250 | `dbdc1fd423a976178b812634f427eee89d79de633922ce18d11589d73b01191d` | `626be2d40984bbd98a8cc0de009b3065d3a197700d2d6043d356ece0c689144a` |
| 4 | 16017804845 | 16245708169 | `6bf71c2d3e7bf13062f6d2da49381f53b2fd25785e952cb435e32b08f67eb313` | `63913314726d1149ef5913c87bc4b6e26cc808509f450a08803ae04fda91471a` |
| 5 | 16018629786 | 16247946940 | `b94485c077413d51c75b5172732a6116a089cf516054215abe4fc3067ba43924` | `aecc80a0a892ee1e392617cdfd41c3a4bc8f86ae487cd4041f9c10fc2c6bd0b4` |
| 6 | 16019817611 | 16245807895 | `2ac233bdc96cbd876c483bfa058b2854f909f56c41940bed89fa64a126956fa6` | `6342d5268256dea39c2caff676e68632ce2f56551869ae5c7efe1eba4725b532` |
| 7 | 16019781340 | 16248277744 | `38077ba50cd47731149bbede37fd1b557c2374867cb701cc64f4339bdc563697` | `3049211917dcaf31f66ae7aae4a314d18dfe6d40a85b961e5072eca177cb84fe` |
| 8 | 16018767316 | 16246914615 | `6196b641b8ba16a7497577ede40a47182c7976db9b55eabdf1d9e36058c73fdb` | `e5c5149c410000d7c73fd37cb04f8a8b14cd76a01f3f17b97b6e298c8dd1df05` |
| 9 | 16019171512 | 16247493414 | `8321aad14fd008a05f3d6759f66308ff7c3ef6319ce358ea2992d74a8ce93736` | `3cd973383dc5ab431b13b05108ce0361d445d18581399ad2aac1f786d962d8aa` |
| 10 | 16018569691 | 16247311312 | `894c03b5a92c31d3f02f669a5a5b0bd225f259f80a4da5ed6dece0101dfb35f3` | `d1a6b18ceaf44c4f6b486cfcde2dbc8da270b6344f8dbd4319b7a0d79a2b0225` |
| 11 | 16019722043 | 16246153323 | `7827e20dda5a1b924e32af56b7e9b07dcd03f1c079e00a9f8deb742c6544086d` | `4c561d1c4cb5389cb6d3aa513a517b8e99f842915268bbe02571aa4a440ff63d` |

Of 657,510 reported differences against the historical baseline, 657,486 are identical, with no key added or removed. Shard 4 records three Cincinnati Ordo changes and seventeen Cincinnati text heading changes on May 13, 2026. Shard 5 records three Holy Family Dayton Ordo changes and one Guadalajara Ordo change. All seven Ordo rows change only the Vespers notice. Two shards reorder identical keyed records; no payload changes result. All seventeen text pairs were independently rendered with each of their reported secondary languages; each full before/after hash matched Actions, and the entire prayer body after `Ad Vesperas` matched across both versions. The replacement is confined to the notice. This compares the fix to the migration candidate, not the migration candidate to the older baseline.
