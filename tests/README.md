# 资源安装器离线回归

在 app 根运行 `python3 tests/test-resources.py docker/plink2-resources`。
在 Linux 容器内需使用本候选中的 Python 与 helper；测试只在唯一临时目录创建合成资料。
覆盖固定清单、锁、缓存恢复、原子完成、权限、幂等、校验损坏、额外文件、symlink、
receipt 和无效 URL/大小/SHA/文件名。Apptainer 默认私有 umask 下也必须通过0644/0755门。
不下载真实数据；生产下载和真实wrapper只读共享是独立验收层。

## 资源发现与路径边界

运行 `python3 tests/test-discovery.py --out <新的私有测试目录>`。
测试直接提取当前 `src/main.taf` 的资源发现函数，仅将两个默认 site 位置映射到该私有目录，
解析冻结validator路径后逐字逆变换断言其余函数未改，保存source/function SHA与72项回执。覆盖个人/site/override
优先级、失效symlink、损坏或空的高优先级root不回退、关闭开关和真实含空格物理目录。
这是隔离发现契约，不是生产system部署；须配合当前冻结wrapper的真实三backend只读bind。
空格参数测试还必须区分普通shell引号的已知失败与literal-quote成功，覆盖输入、输出及helper。
host `RESOURCE_PATH` 使用普通环境变量引号，不能误加literal-quote；见README与help。
新增READY重新签名后的错误ID、大小、缺许可证负向；helper与自动挂载必须同时拒绝。
缺宿主Python3明确失败，不能静默跳过校验；关闭开关及手动bind另行验证。

## beta 1.3

`beta-contigs` 在独立 scratch 比较长 contig、NA、空集合与严格模式。此前的 missingness、纵向合并、LD score、MTAG 和压缩往返仍作为运行期门。资源单测新增保留 ID 冒用和暂存硬链接负向。真实后端的信号、续传、站点只读/跨用户与最终尺寸由对应版本的维护者验收记录保存，不在安装帮助中混列旧版 PASS。

## beta 1.5

`beta-import` 精确比较 VCF 4.4 GT 前缀的相位及 PAR1/PAR2 的 chrSet 往返。
它是独立的离线运行期 smoke，不进入 Dockerfile。当前官方源码的其他合成导入、
缺失 dosage、筛选、染色体和 GLM 回归在本轮证据目录运行，不修改上游算法。

## beta 1.6

`beta-meta` 在全新 scratch 使用显式小型汇总统计，验证重复行/NA优先级、逐研究列、
A1/A2完整匹配与翻转、A2缺失、坐标/染色体别名，以及 `no-map` 隐含的 `no-allele`。
固定当前 tag 的官方 GLM permutation 测试原件另外经真实 wrapper 执行；包含混合性别
警告、显式按性别分层及仅常染色体的对照。全部为 runtime，不增加构建期数值门。
