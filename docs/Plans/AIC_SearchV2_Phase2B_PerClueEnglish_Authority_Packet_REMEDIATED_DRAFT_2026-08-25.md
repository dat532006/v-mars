# AIC Search V2 Phase 2B — Per-Clue English Authority Packet — REMEDIATED DRAFT

## Executive state

```text
REMEDIATION_BASE_SHA=b5d9250a89caf31b3a0de3ae92efb60f500baf1d
FORENSIC_CHECKPOINT_SHA=b5d9250a89caf31b3a0de3ae92efb60f500baf1d
FORENSIC_CLASSIFICATION=CASE_A
FORENSIC_CLEARANCE_EXACT=true
Q16_TRAKE_AUTHORITY_LOCK_SHA=66cb623dc85e76a60fb738b79e80880d4b294544
Q16_AUTHORITY_EXACT=true
Q16_N_EVENTS=3
Q16_PHASE1B_SEMANTIC_CLUE_COUNT=3
Q16_PHASE1B_SEMANTICS_CHANGED=false
HISTORICAL_INCOMPLETE_DRAFT_SHA=8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8
HISTORICAL_FIXTURE_SHA256=bb2a6d41188be8e2ba947aa73056b03d202eccd19c9a4aefa8acb6c35c60094a
HISTORICAL_MANIFEST_SHA256=35f99f1c730ed71ec31564fc78818ba9e20e7f2b8eed1c0e0603dc9e6ef09656
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_STATUS=HUMAN_REVIEW_PENDING_CANDIDATE
CURRENT_YEAR_BINDING_ROW_COUNT=41
CURRENT_YEAR_BINDING_RESOLVED_COUNT=41
CURRENT_YEAR_BINDING_FAILED_COUNT=0
CURRENT_YEAR_UNRESOLVED_COUNT=0
CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_COMPLETE=true
TRANSLATION_LOGICAL_CALL_COUNT=41
TRANSLATION_QUALITY=NOT_EVALUATED
TRANSLATION_QUALITY_GATE=HUMAN_REVIEW_REQUIRED
PER_CLUE_ENGLISH_HUMAN_APPROVAL_COMPLETE=false
PER_CLUE_ENGLISH_AUTHORITY_LOCKED=false
PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED=true
READY_FOR_PHASE2B_ENGLISH_AUTHORITY_HUMAN_REVIEW=true
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_IMPLEMENTATION=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_IMPLEMENTATION_STARTED=false
NEXT_ACTION=HUMAN_REVIEW_PHASE2B_PER_CLUE_ENGLISH_BINDINGS_41_ROWS_AND_D001_D020
```

Draft lịch sử tại `8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8` vẫn là evidence bất biến: 41 identity
có mặt nhưng output chưa được capture. Remediation này không rewrite lịch sử và
không redesign translator/model/schema. Nó tạo artifact kế nhiệm tại path mới.

## Translator authority and capture method

```text
IMPLEMENTATION_SYMBOL=backend.aic.translate.VinaiTranslator
MODEL_ID=vinai/vinai-translate-vi2en-v2
MODEL_REVISION=ae7baa85da07dbe8e23ac26a9f5ef560c17e2138
SNAPSHOT_DIGEST=3aba0698089a748ac3762638594a54f54f88edbc4bcb8e13b4a932ced4ee378c
WEIGHT_SHA256=cd3762c85e4c09e84aac3eec2dabcbc2db9160f13ddd806f44ca283e5cb4acd8
SENTENCEPIECE_SHA256=cdbd2277deee13a943b702c0131ea9034d00c2288f332ee0c5fea520b07ea936
VI_LANGUAGE_TOKEN=66770
EN_LANGUAGE_TOKEN=66750
TRANSLATOR_IDENTITY_DIGEST=c7c8a7ee08eee6725197d306247f31181dcb8e65d20ef755020eacdc7fce9946
TRANSLATOR_CONFIG_DIGEST=8dd4ec4527e94a2e170f50868bcfa65133157f62e582187b0155f5cf09912e48
DECODE_CONFIG=do_sample=false;num_beams=5;early_stopping=true;max_length=512;length_penalty=1.0;forced_eos_token_id=2
DETERMINISM_EVIDENCE_REUSED=true
REPEAT_DETERMINISM_EXECUTIONS=100
REPEAT_DETERMINISM=PASS
DETERMINISM_PROBE_RERUN=false
NETWORK_USED=false
MODEL_DOWNLOADED=false
REMOTE_MODEL_RESOLUTION=false
LEGACY_TRANSLATION_CACHE_MUTATED=false
TRANSLATOR_MODEL_ARTIFACTS_MUTATED=false
HF_SNAPSHOT_MUTATED=false
```

Một resident model instance được load từ exact local snapshot. Sau khi 41/41 source
keys validate, script gọi `VinaiTranslator.translate()` tuần tự đúng một lần cho
mỗi clue. Returned resolver output được giữ nguyên làm `query_en`; contract áp dụng
không additional strip, không Unicode normalization và không semantic post-edit.
Raw resolver output và contract-normalized output bằng nhau 41/41. Không retry,
fallback model, hidden translator, cache write hoặc manual correction.

Probe 100/100 không chạy lại vì exact model/revision/artifacts/config và runtime
versions vẫn khớp evidence đã chấp nhận. Rerun sẽ vi phạm remediation brief và không
tăng translation-quality evidence.

## Binding and completeness

```text
BINDING_SCHEMA_VERSION=per-clue-english-binding-v1
ENVELOPE_SCHEMA_VERSION=per-clue-english-envelope-v1
RESOLVER_VERSION=per-clue-english-resolver-v1
BINDING_KEY=(source_plan_digest,clue_id,clue_excerpt_sha256)
SOURCE_PLAN_BINDING_VALIDATION=41/41 PASS
BINDING_KEY_UNIQUENESS=PASS
QUERY_EN_HASH_VALIDATION=41/41 PASS
BINDING_CANONICAL_DIGEST_VALIDATION=41/41 PASS
SYNTHETIC_CASE_COUNT=24
SYNTHETIC_CASES_CHANGED=false
CURRENT_YEAR_TRANSLATION_HUMAN_STATUS_PENDING=41/41
APPROVED_OVERRIDE_COUNT=0
HUMAN_MODIFIED_TRANSLATION_COUNT=0
```

| Fixture | Binding key | query_en SHA-256 | Binding digest | Attention |
|---|---|---|---|---|
| P2B-EN-C001 | `92c9600a53acf0305d5c3f56b530457173387b929e0db683da4f1f2931c01403/sem-001/1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d` | `5db56bafae9d058588f1d64825de50090a45561292cfa05ef5723dbd2c433097` | `eff2d4a47546f8a25eaa196c0686d36d6541d9daad3dc7879a9bf0191ebdb482` | MEDIUM_ATTENTION |
| P2B-EN-C002 | `d62d510f61a15808c3daa576fc5726c7bcd40f42227044de95fb41748187428d/sem-001/c4091679fa8ada338c0317caa55a17b3faac7a46a1b369446db3d5b99d0d4345` | `b712f9c67b87dd03d56b324decb0ca95904e477dc6453a7ff314fd012ead3272` | `c8d84af4d386dc3a53cf7aa93df52f6e04e68e8a35076fba50bc53d1267b0041` | LOW_ATTENTION |
| P2B-EN-C003 | `d62d510f61a15808c3daa576fc5726c7bcd40f42227044de95fb41748187428d/sem-002/339ed7ccb831ea208f712ced8e17c4fdaf5c80518e68c61dd0330803ab931a86` | `19dec38277f5ac8dc4187d25b6d241ee5815af5809fbb4f5d75e7ad95619a334` | `8b2cfb17b9be7333e085afbc5ba4587ec5aac7566552f506390e131caf5d39e4` | MEDIUM_ATTENTION |
| P2B-EN-C004 | `36a7ba1e0aeeb9658fce450714168d4e1b01e702fe8726faa2d3c29622fa9f9b/sem-001/a8b898f2c8428e9b74e991a2d28ba2d02869e89c02dc812d9de2016c2c3e53de` | `03b4a69f19835b3aa7d7c17f5c19be4d703962187ef6ffe4f327fc3194a5f2b7` | `cf18eb96e3bf630c6b06c823837e9f40c26dc8122af830fed858e54d92b8229b` | LOW_ATTENTION |
| P2B-EN-C005 | `36a7ba1e0aeeb9658fce450714168d4e1b01e702fe8726faa2d3c29622fa9f9b/sem-002/c43e064573c83473fb75f4097abfa834658efba1557b42fb4c7e37a401296c0c` | `e2f62646259cffd1728dd35d02ffafd83725300d5825dcbd5b906fed1356a252` | `0970e63bbd088ff15d07aef4bd610ebcf5e6468f143e4f59ad2e472721d13ff9` | LOW_ATTENTION |
| P2B-EN-C006 | `66685804e8f253249cf72b7d6b3be94b2328c81b90af9291f6b25ba95721b3d0/sem-001/a208c01de2c1563bbde2830b9c063a8c4af262b5805f2eac4021558d0c498bec` | `f1884fec6f034f74645033d2cf74a6ce93b9668b5762c359b6916add35b04ef0` | `6c8fb852528739a5a0e7ac76ca30b813416c506b7f54c654b13734650712e734` | MEDIUM_ATTENTION |
| P2B-EN-C007 | `66685804e8f253249cf72b7d6b3be94b2328c81b90af9291f6b25ba95721b3d0/sem-002/a4fd9f84d4d4be8f9f002b7748367f6cb859210cf3836695decf7a3ebc0a3f37` | `7afc32b94e57b369d57701a584568b04ff795d4a164a4aa1acc43abb47729721` | `aa643f43c86b7b7e9a6282a9d829cdca56325886e7d4337365fda7ac1f714ae6` | LOW_ATTENTION |
| P2B-EN-C008 | `f32be2d51aa1b067aa7973745c82fa6cf2968e1a4ba6262bbb844fc58c52cc51/sem-001/14ffd2bc966dbfe33ce1a90da1a91f1f69d021468966aa6425580d646e397633` | `672d8c7a87a61067625ead6b428c650b5f17d084db9232553591d25817657dc1` | `d6efaee46ca87c8007b66565b63c040d298433164ec757074f46aa4554b7d678` | LOW_ATTENTION |
| P2B-EN-C009 | `f32be2d51aa1b067aa7973745c82fa6cf2968e1a4ba6262bbb844fc58c52cc51/sem-002/ff240e8ac3e6f188c9bb80edca6a4e96feddb6f0bf36d0d3e8153291b64ee966` | `33a5ece01a9bb4a25eb566bdbd734a163557a0717ac16ff15a81799ee8114587` | `55f04c0f0eb739c6ce852e26a7a4e14dab916e16f49c21b6fdbfaeb36d203ea4` | MEDIUM_ATTENTION |
| P2B-EN-C010 | `88df4945d70a97c7f3492f7783cdb0829850a50b641988677f6205a7d621f05d/sem-001/c9bad3a24e3c5d41f30718e300d98a70178cdd1c714798297a06ea619277bdcf` | `34ab5c3184adc67c6310a43de3687815f990cb11d05a8054c760398b6938b8bc` | `5fc65afbdc4b21ef66d6a7bfb049f959e0c1ef0fe86618eeae37dbb84173d7ea` | HIGH_ATTENTION |
| P2B-EN-C011 | `80f3cdefdb6e40d8be9ab70720c26f655a386b4275d645b1b55e339afb1f2eb9/sem-001/8cc2eea43f46c9a75859102821e6945a64cdec6942329cca99a5c52a89dd3495` | `f5acb703839ef91d29f6173d91ab35cab55cb8d76df383b2c38ac4bee327d47f` | `835a664296505cb67690990b450fb59b33472825a644969561210da7ff245a5d` | MEDIUM_ATTENTION |
| P2B-EN-C012 | `80f3cdefdb6e40d8be9ab70720c26f655a386b4275d645b1b55e339afb1f2eb9/sem-002/36f7903b359b5953248399a0209ede1f2b132580976689aefa7dc78293ffe763` | `a2e60eba217aad4cc5db83c2c9776225f04cd0a6e909b6e4b17ddf8abb8ffa28` | `33db5d4cadb1a080624852cd0aa8fb88698548c4c7e315499cbb1b1e2374dccc` | LOW_ATTENTION |
| P2B-EN-C013 | `6a7f93102c817888342c2af871f9388bdd2f045e67c9ed92e1de3ff484b460a5/sem-001/02cc02bce507c0cf87aec7d164e112fe9f8ad3f12814ae0f7f17d5df2b3df23a` | `b4e1907208822972748634bfc5304150882a43a49ce8019f94d3daf5ae3e69da` | `c89bdf856c5b1ef9968a2e882691db14c403e72b7f7163344ecbd08458c3957c` | HIGH_ATTENTION |
| P2B-EN-C014 | `6a7f93102c817888342c2af871f9388bdd2f045e67c9ed92e1de3ff484b460a5/sem-002/5d2d7d99afc51eba2962a3cf62a828402f7084ecebcb1f0c5b08434fc9ce21dc` | `36c8be6c96bf81a855c532f8eb05c7246e6549063baab7409251d1fe0a80b082` | `dbe1166150bf3968b830b745830b77210eb8c2d24c468c7618ad11b783d75490` | MEDIUM_ATTENTION |
| P2B-EN-C015 | `d5ca821e809b99718c0ea3d5b2e3764ec91577825921690bd8c5c2f76ca0e7dd/sem-001/4c50ebd49dfbb4dc9d3e4cd27a20dd7003fcdd7ed6448f93cf7ebf71f74504cd` | `7ea8d985421205e005195990b6e742d3d36ca3884522a8f09853b09e636bb146` | `d36ea96d7e5fda547a5262a0d581b8f887432c71b75ee2ee46c57d710fb3bb51` | MEDIUM_ATTENTION |
| P2B-EN-C016 | `d5ca821e809b99718c0ea3d5b2e3764ec91577825921690bd8c5c2f76ca0e7dd/sem-002/14d0e1cd1a46d0c82f1d77b328c425fd447c74992a812112994fa1561f6d83e7` | `9d04f0b7f082bc7e9c18b506d47a7db27abfb29c532ce0b34c1ee6fad4475bf7` | `09493219ea64776f09c7d8462cb988054e4e6c927db3de56932fe64ad6ee3c3a` | LOW_ATTENTION |
| P2B-EN-C017 | `5c1c4d4c855aee2e092c3d7210837a00f23c37eeb6664874943c5da6eb468472/sem-001/cf6f4637d24efb830553f551a01cce83934dc57d414c6a1cb1ea9b6aedfc23de` | `3f0d956beb47813c8e6961c5ce1a6d7edb7b8872f3dbe5b1fcbd6c43cb0dc59d` | `23268b369a90bf598e0d31bcf45448728bfc79fd0e56b06424acac1728a619e3` | MEDIUM_ATTENTION |
| P2B-EN-C018 | `c6ff794f105fa203b71254833d646b71fa74fbcf1a8a4b14d6f314f678ed954f/sem-001/9a9c3d63b723f36894b9ba6d7c8f8ed4b285b2a9278888baa365b29bce7cfbdc` | `9552976f6b6c12ada62b1bb618e2dbe0008e61b33fa79564ea9880672b33cb78` | `ab2431c0402988fb2d9e1698614d36ff178ea92fbb624905debdc6f16ebc11d6` | HIGH_ATTENTION |
| P2B-EN-C019 | `ccaf086d0422f0d838efb115fdbd72eacdefecc24e0ba01059872403c2c80850/sem-001/d5341db91585adf12cac5d463abc41fbf6fdd589ee9b7b02f475a9650e388709` | `1e9a8b1ff35d6662edf31ac85e506e0304a239de9c298a005015a786652fea93` | `90570bf79e83b017899ece1b2ea60b14eaa7fe3106aedc0f8c6ffc56455721e1` | HIGH_ATTENTION |
| P2B-EN-C020 | `705f72dfd4faa602c0a75ffc4c42b0f75428972b4f4c7df79033c8752f564f43/sem-001/9f4b16307a2cf0a2991052bb10eb6ca831d177e38a410841b0136ab54c8f3c3f` | `8d5f7f8ee6c9e7e5393608f5612335b16604195a56b8bce25a87e29b8803b2cc` | `12b4ef01ce86b68ac45521ae94baac1e6945afa9ff76c491cb63b9f34c495ef0` | MEDIUM_ATTENTION |
| P2B-EN-C021 | `a1b14771270e37cd7578a4c74fed93e3690568fe0eaa4cd608bcc30537375daa/sem-001/02cc02bce507c0cf87aec7d164e112fe9f8ad3f12814ae0f7f17d5df2b3df23a` | `b4e1907208822972748634bfc5304150882a43a49ce8019f94d3daf5ae3e69da` | `3caf142a929899078f3e40c51479e8779f2b2bcd9d5ffb5d188ef07c12ee4874` | HIGH_ATTENTION |
| P2B-EN-C022 | `a1b14771270e37cd7578a4c74fed93e3690568fe0eaa4cd608bcc30537375daa/sem-002/5d2d7d99afc51eba2962a3cf62a828402f7084ecebcb1f0c5b08434fc9ce21dc` | `36c8be6c96bf81a855c532f8eb05c7246e6549063baab7409251d1fe0a80b082` | `e6b58dc4401ce9fe8d5058ad468c9fa5badc5f56719a5a714b6a1f372bee6ea8` | MEDIUM_ATTENTION |
| P2B-EN-C023 | `397d462d34e9f42fffe5bd898eb85dd6a2372b2c08ae01fc3bed3ce14268a916/sem-001/096ebbca09574e91619f745f77a776e96b6387af088866c71975d3e9519f1778` | `bd3022f71e922543439c744a2e68fce83cf3cfa326396e9d12c09941edd4d6a5` | `c55fce3ae773a4dd4ad07d7c911921f27e65e8985424b4a0121eed442bf83a1b` | HIGH_ATTENTION |
| P2B-EN-C024 | `397d462d34e9f42fffe5bd898eb85dd6a2372b2c08ae01fc3bed3ce14268a916/sem-002/17dde6e59d947e8c91e81d7574f5151854cc037f3b78fbf69550357b510c2d13` | `9ae9cf31b555f976752627a5f8a0c2d2c1b4cff0b024656c1eefcf7fee44cfc3` | `ee4bb878eaf89d40b9c9c035535eaefd2367c11a37589932c84cdb1e36bd410f` | HIGH_ATTENTION |
| P2B-EN-C025 | `dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79/sem-001/8e695ff8ea2ad60c83f5df232598646a8f7b7bd6da71390e17ed398bb77f1600` | `a88706aef81094881874a0a7476acbb8fd4f4e7e49de468f59cf75fc4705a396` | `6cb4bd964b8a89ebce69beb19b52c81fb2a303983dad17b1066c679a3a2bb678` | MEDIUM_ATTENTION |
| P2B-EN-C026 | `dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79/sem-002/e42949af69b2ff0bfb2d1ae4ae58c337df7812c47dabb1482bd5f6b2c59a35e0` | `8436e6306affedccc8a9f00e035d3450980bdcc1908970c07baef2168f1a8feb` | `58e0c1866108bc925493555a366447c48342404eabf9ec1bcba418d7850e50f3` | HIGH_ATTENTION |
| P2B-EN-C027 | `dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79/sem-003/2563ed376466148ff64ea6f32008c5da3ea2876846ae7a0a0bcd389d19f641aa` | `ff960cb3bda3f8e171b3c5319adff2208cf9794f99175c48ce651844c4d3afbd` | `033d2d6614bf52fef5df35d1ac60a063a0d26364011bb3afff0f97114518a1cb` | HIGH_ATTENTION |
| P2B-EN-C028 | `247bba33c851ea91cc9789bc5cb30e1a9fa93100349a5f498d94c92b5fe24325/sem-001/19cb72ef6e73835603c2880f933130af50b10829c6fcae8d42a5838e57f76883` | `ed320a78dc1141bd97f68aad243898c7822e7cf983516c73b9f623d9f847ce0f` | `f96c4dbad16222b681eb472a1dc8e4bed7d52178397fd613679141cd682a9cfc` | HIGH_ATTENTION |
| P2B-EN-C029 | `247bba33c851ea91cc9789bc5cb30e1a9fa93100349a5f498d94c92b5fe24325/sem-002/91ce05211123c90fc169a858214ca311e5890c24a8a3a3e26cef251885a12648` | `d12196825c3b45ebd4e567f9b9079643881529b0bbebccce1b6be717532db6d5` | `7cf03f37fbd95a77fc60954fe6d2a8e1e11cbf2271f03d51cc11be9d13863d26` | LOW_ATTENTION |
| P2B-EN-C030 | `e233618da531b0f1e88ddd11f486d40f4e5c97d822296c30d52f39e99616efd5/sem-001/1060001e7d9e9761ca4814f5193ce96b55d227fd49dfb6ea0ed10a4e4bc93f97` | `d0515412b96290943b18a9087656ed84cd6fff6afdc93b15d89f91e8dfc13043` | `d576b921b27a014c6d280cc7bbacb84c58da9fc22a9c89dc795494b72d00c451` | HIGH_ATTENTION |
| P2B-EN-C031 | `c168e7adcb74c7295ac9ff367cd8825b3e53e901014cf4d34c93d8cab4f62069/sem-001/89a6b325e40c58a4446aa46f2cb6a0ee4ee0170e18be9f2e4a36e46ef04571d8` | `77c2da10f6d361d2bab9a995dbd8bde6b3e499917d6904f2b3a8e3c8f2b75477` | `052ab659fdada76ec6ff78586cf8afe33cbb83d94be38e90b7738b23e23e13c3` | HIGH_ATTENTION |
| P2B-EN-C032 | `cff8751ebe6cfd8b68d74535c83f13a62ecf2ce704e57f3c6e3af554baf18b68/sem-001/aba85bb3fc262a31d2dbaf8711e68fbb0ca54a2a417f2a1e96d90a1b44c85af8` | `5dbc27ebcadbf673c742e34de00ef007ea07a05c19b9cded266a7c76d26d900d` | `a238d457d75782284cd868b4e8674c1c7f9901e97df8a0becde0688987ac593e` | LOW_ATTENTION |
| P2B-EN-C033 | `cff8751ebe6cfd8b68d74535c83f13a62ecf2ce704e57f3c6e3af554baf18b68/sem-002/008314e4c116117442447820c7b0b9edbe3a6200e4ad840803be1b58c4a3846b` | `0966a44f94561df2ca7222ee05def6e45259eb27712416644d413b268e421c30` | `4b9c9a42acb78c0a4ac5ceded071197f4a49eca79782240dbcfaf982c6476dd9` | LOW_ATTENTION |
| P2B-EN-C034 | `536c2b8d2fc9f7e43297c5e2e349f8c267a0b058ce07cd6c8deb7d007223b5fc/sem-001/8c8908acdab79c445766b0f729ca677e6d2402530ecebaa29a78bf76cabdc981` | `19d7c0226d47e98712e1be6eb2af3709e77efa8f47352e3bf04c172d7a3ee6c3` | `99fba09ab68258fde05ccfad2983445754aa3afec49c1c34d088c590b74b3895` | MEDIUM_ATTENTION |
| P2B-EN-C035 | `536c2b8d2fc9f7e43297c5e2e349f8c267a0b058ce07cd6c8deb7d007223b5fc/sem-002/fa1c1a58426b2f9dbbb9abf2d154e27e9f79c44ec84e534326b2dd25ab5fa4f5` | `138639b714694f1ec8d2d65ca9f9ceaef03740e3507706ee4bd296f48651d9e8` | `af24c7012cdf2c663fc3eea990540d448f82ba4b34d1c179c6719a06cc65e04f` | LOW_ATTENTION |
| P2B-EN-C036 | `71e74ffebcef4fcb92db808366485ada87652f8edab819fbc7770fe62295a317/sem-001/1231aba463169a537b43e0353ac0c8ba0376e19a2f9c1e88c50d460d72198ea5` | `1317d52b073400d77405dfa7e91a506f98bd8485a3590299aa7008300dfb0707` | `4704a5657ba8a093762b3dac61dd1e06877e1e05e3cec02cafc5b7235b2c4bf9` | MEDIUM_ATTENTION |
| P2B-EN-C037 | `1d0005eae52e36b6fd6074437fc60bcb4e8fb5bc62904ca43f03e395bcff060c/sem-001/a0afed85689c81a41641ddf3568d6b99c84e76db37ef34ed33a287e8531c0011` | `2479c2196c9696116fe96ae98a25f95db23c70e7b3fc3195de5d828269b7e4e7` | `e9902f0d1a25412d51f6ed00eb886228eeb8050e79b2d377da9ee5b196300b46` | MEDIUM_ATTENTION |
| P2B-EN-C038 | `314489efc99ed29056e7525a6e09b3e6d813de4204211efd204959a9e798b69c/sem-001/6b2fdff1c956f11916b534f50edd0f12dd9c678cf7d0914d027bd98bede03fee` | `00c32184e04e788bb1de0b197d8750e334dc808e8c274808f14459dc0dfae8a8` | `ba062e90a855cb4d6308c9c89740d3e2aeea3e05474aca6fd989d3155dcf8ee5` | HIGH_ATTENTION |
| P2B-EN-C039 | `314489efc99ed29056e7525a6e09b3e6d813de4204211efd204959a9e798b69c/sem-002/cd3ec858bd283ccb6e32c95ba4b81d263740bd22911bc837347efa0d5d874de4` | `513012a02ddc96861c15d3d0cc5794ced5970fb83ea75b8040c87ac15e363104` | `a4d89c8ef6452dfc57bc9ea122807e214a2a1e688df5edfc8f96adbf1e5ba00e` | HIGH_ATTENTION |
| P2B-EN-C040 | `314489efc99ed29056e7525a6e09b3e6d813de4204211efd204959a9e798b69c/sem-003/69ac5fb91d28cd11d1794d8e1ac30c7d4620fb8f1bdad554edae3ae90792b074` | `03eef3e0fe46942ccd3543330f5910c466c10688c1f6ae85cd4bfea24146a2fd` | `5eeda92f6dea6b610a4db34c1c179d1a78aba881efca25c06afe0ed600af3cf4` | MEDIUM_ATTENTION |
| P2B-EN-C041 | `16e7312c53a55f59bfa373ae73efafb91fd2226a6de7402fcb689ead1829b258/sem-001/aa9eec58dce5a8debeba82340342f8fce2334acfbf3776637b0532cd1316620f` | `7f2c088488083a70997500b075c501705e468ca6d9babde3c2a59b7eb8c44e43` | `8e411ded4c45832875a59b283f2f5339d8c1d27126a21b88e249de1084eaefb5` | LOW_ATTENTION |

q16 có đúng C025–C027 / `sem-001..sem-003`; prologue không thành clue thứ tư.
TRAKE cardinality `n_events=3` và translation clue identity là hai contract riêng.

## Human-review attention

```text
HIGH_ATTENTION_TRANSLATION_COUNT=14
MEDIUM_ATTENTION_TRANSLATION_COUNT=15
LOW_ATTENTION_TRANSLATION_COUNT=12
```

| Fixture | query/clue | Candidate English | Flags |
|---|---|---|---|
| P2B-EN-C010 | query-p1-6-kis/sem-001 | The story began with a man in a dark blue suit, white shirt, and tie, sitting on a large chair. He held a rather large rough gem in his hands, which he brought up near his face to observe. On the right is a woman wearing a black business attire and a pink - and - purple hood, standing beside her and smiling. Next there is a panoramic view from above of a large - scale open - pit gem mine with multistage deep pits and a surrounding transportation road system. | RELATION, PERSON_REFERENCE, OBJECT_TERMINOLOGY |
| P2B-EN-C013 | query-p1-8-kis/sem-001 | The cook takes turns placing sticky pieces of ingredients and flower - shaped slices onto a plate that is steaming in the pot. The ingredients are arranged alternately around the portions of food that are already on the plate with chopsticks. | RELATION, OBJECT_SHAPE, OBVIOUSLY_MALFORMED_ENGLISH |
| P2B-EN-C018 | query-p1-11-kis/sem-001 | Slow - motion shot at the finish line of the cycling race. The camera angle close to the road surface captures the moment of finishing in the following order: first, second, third, one in yellow, one in black, one in blue, one in black and one in blue, one in red. | COUNT, TEMPORAL_ORDERING, RELATION, COMPARISON |
| P2B-EN-C019 | query-p1-12-kis/sem-001 | It can be seen in the footage that there are 4 drivers hugging technology in the gas station, of which 3 are waiting and 1 is driving from left to right frame. | COUNT, RELATION, OBVIOUSLY_MALFORMED_ENGLISH |
| P2B-EN-C021 | query-p1-14-kis/sem-001 | The cook takes turns placing sticky pieces of ingredients and flower - shaped slices onto a plate that is steaming in the pot. The ingredients are arranged alternately around the portions of food that are already on the plate with chopsticks. | RELATION, OBJECT_SHAPE, OBVIOUSLY_MALFORMED_ENGLISH |
| P2B-EN-C023 | query-p1-15-qa/sem-001 | Map of earthquake distribution in a region of the world, with a glossary on the left of colourful symbols corresponding to the epicenter locations of different earthquake grades. | OCR_LIKE_TEXT, OBJECT_TERMINOLOGY, RELATION |
| P2B-EN-C024 | query-p1-15-qa/sem-002 | Without annotations, how many earthquake locations have fourth - degree earthquakes recorded? | NEGATION, COUNT, OCR_LIKE_TEXT, OBJECT_TERMINOLOGY |
| P2B-EN-C026 | query-p1-16-trake/sem-002 | E2 The first moment the lion completes the rotation on the cylinders (the first moment the lion's legs rest on the cylinders after rotation). | TEMPORAL_ORDERING, RELATION, EVENT_PRECISION |
| P2B-EN-C027 | query-p1-16-trake/sem-003 | E3 The first moment of the lion dance. | TEMPORAL_ORDERING, RELATION, EVENT_PRECISION, MISSING_ACTION |
| P2B-EN-C028 | query-p1-17-qa/sem-001 | The clip describes the consequences of severe landslides, soil and rock spills that completely obstruct a section of the pass. In a close - up shot, a road marker can be seen with the red top barely visible, much of it buried in rock. In the final scene, a motorcyclist is struggling to maneuver his vehicle through a muddy area, on top of which hangs a green object. | RELATION |
| P2B-EN-C030 | query-p1-18-kis/sem-001 | The footage shows the act of presenting the dish after the completion of the cooking stage. The noodles are put first in an empty bowl, then the cook in turn adds the broth and ingredients such as chicken, carrots, lemongrass, and cat mushrooms to the bowl, and finishes by dropping a stem of cilantro on top. The next shot is zooming away from the bowl of noodles, and we see that next to the bowl of noodles is a small bowl of dipping sauce with two pieces of chili. | COUNT, OBJECT_TERMINOLOGY, OBVIOUSLY_MALFORMED_ENGLISH |
| P2B-EN-C031 | query-p1-19-kis/sem-001 | The unicorn controlled by the two men is standing upright and spinning on top of the column. After a few seconds of rest, the unicorn suddenly jumped over the two columns next to it, dropped its head, and grabbed the pumpkin and the yellow flower. The scene ends as the unicorn continues to jump to the next column. | TEMPORAL_ORDERING, RELATION, OBJECT_TERMINOLOGY |
| P2B-EN-C038 | query-p1-24-kis/sem-001 | The clip was cut from a report about a group of artisans who made handmade slices from hyacinth trees. | OBJECT_TERMINOLOGY, OBVIOUSLY_MALFORMED_ENGLISH |
| P2B-EN-C039 | query-p1-24-kis/sem-002 | The first is a single scene of orange blossoms from left to right, in order we see 4 products: handbags, flower pots, teapot sets and handbags. | COUNT, RELATION, OBVIOUSLY_MALFORMED_ENGLISH |

Attention metadata nằm ngoài binding canonical digest và không phải quality gate.
Các output kém như C019, C024, C027, C038, C039 được giữ nguyên; không có bad
translation nào bị sửa bằng tay.

## Artifacts and human gate

```text
REMEDIATED_FIXTURE_PATH=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Fixtures_REMEDIATED_CANDIDATE_2026-08-25.jsonl
REMEDIATED_FIXTURE_SHA256=2b0232be2806bfb83cf7ee646d65da7777c3e88df6e1fcb37408562ae1109d50
REMEDIATED_FIXTURE_GIT_BLOB=11cc8602043ed67e7c00dbf6e1edcb4f8eb55a47
REMEDIATED_FIXTURE_BYTES=124151
REMEDIATED_FIXTURE_RECORD_COUNT=66
REMEDIATED_MANIFEST_PATH=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_REMEDIATED_CANDIDATE_2026-08-25.json
REMEDIATED_MANIFEST_SHA256=92b5c056e507d094d4b95aacb9f02c4dd7487341c877c9ab89dc5d06e00363f6
REMEDIATED_MANIFEST_CANONICAL_DIGEST=e8dffe8d7cd355ad6f2d93b891e29ac6c530c9290b0b96c16372262eea055170
REMEDIATED_DECISION_SHEET_PATH=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Human_Decision_Sheet_REMEDIATED_DRAFT_2026-08-25.md
REMEDIATED_DECISION_SHEET_SHA256=98b1560aa3f8100c56b12a05b10e20d4616ae132afb559264338bf5689063dca
P2B_EN_HUMAN_DECISION_COUNT=20
P2B_EN_APPROVED_DECISION_COUNT=0
P2B_EN_PENDING_DECISION_COUNT=20
```

D001–D020 và C001–C041 đều `PENDING`. Candidate strings là model evidence, không
phải human-approved translations. Remaining blocker chuyển từ incomplete capture
sang `PER_CLUE_ENGLISH_AUTHORITY_NOT_HUMAN_REVIEWED_AND_LOCKED`.

Không có Phase 2B runtime implementation, retrieval, OCR, ASR, production default,
ranking, frontend, q16/Phase0B/Phase1B/Phase1C/Phase2A hoặc `.gitattributes` change.
