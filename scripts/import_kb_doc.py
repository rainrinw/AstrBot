"""一次性脚本：把指定文档导入 AstrBot 知识库（百合知识）。"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import runtime_bootstrap

runtime_bootstrap.initialize_runtime_bootstrap()

from astrbot.core import db_helper, sp  # noqa: E402
import astrbot.api  # noqa: E402,F401  # 先完整加载 api，避免 kb/provider 循环导入
from astrbot.core.astrbot_config_mgr import AstrBotConfigManager  # noqa: E402
from astrbot.core.config.astrbot_config import AstrBotConfig  # noqa: E402
from astrbot.core.knowledge_base.kb_db_sqlite import KBSQLiteDatabase  # noqa: E402
from astrbot.core.knowledge_base.kb_helper import KBHelper  # noqa: E402
from astrbot.core.knowledge_base.kb_mgr import CHUNKER, DB_PATH, FILES_PATH  # noqa: E402
from astrbot.core.persona_mgr import PersonaManager  # noqa: E402
from astrbot.core.provider.manager import ProviderManager  # noqa: E402
from astrbot.core.umop_config_router import UmopConfigRouter  # noqa: E402

DOC_PATH = Path(r"F:\qq_bot\docs\如何优雅地看百合？.docx")
KB_NAME = "百合知识"


async def main() -> None:
    await db_helper.initialize()
    config = AstrBotConfig()
    ucr = UmopConfigRouter(sp=sp)
    await ucr.initialize()
    acm = AstrBotConfigManager(default_config=config, ucr=ucr, sp=sp)
    persona_mgr = PersonaManager(db_helper, acm)
    await persona_mgr.initialize()
    prov_mgr = ProviderManager(acm, db_helper, persona_mgr)
    await prov_mgr.initialize()

    kb_db = KBSQLiteDatabase(DB_PATH.as_posix())
    await kb_db.initialize()
    await kb_db.migrate_to_v1()

    record = await kb_db.get_kb_by_name(KB_NAME)
    if not record:
        raise SystemExit(f"知识库 {KB_NAME} 不存在")

    helper = KBHelper(
        kb_db=kb_db,
        kb=record,
        provider_manager=prov_mgr,
        kb_root_dir=FILES_PATH,
        chunker=CHUNKER,
    )
    await helper.initialize()
    if helper.init_error:
        raise SystemExit(f"KB 初始化失败: {helper.init_error}")

    async def progress(stage, current, total):
        print(f"[{stage}] {current}/{total}", flush=True)

    doc = await helper.upload_document(
        file_name=DOC_PATH.name,
        file_content=DOC_PATH.read_bytes(),
        file_type="docx",
        progress_callback=progress,
    )
    print("上传完成:", doc)
    await helper.terminate()


if __name__ == "__main__":
    asyncio.run(main())
