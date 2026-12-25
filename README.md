# SDK Rule Miner

从 Kotlin 源码里找出反复出现的入口检查，列出值得核对的例外。适合在改动 SDK 前回答一个问题——相邻方法都检查了这个条件，当前方法也需要吗？

[示例](examples/Headset.kt) 中，拍照和录像都要求设备已连接。读取缓存预览却可以在离线时进行。扫描器把第三个方法列出来供调查。如果直接给它加上设备连接检查，就会破坏离线行为。

## 快速试用

需要 Python 3.9+ 和 JDK 17。首次运行可用 Gradle 解析 [依赖清单](dependencies.txt)，本机验证环境为 Gradle 7.5。如果本地 Gradle 缓存已有这些 JAR，可以跳过第一行。

```sh
gradle prepareMiner
python3 selftest.py
python3 mine.py examples/Headset.kt
python3 mine.py --json examples/Headset.kt
```

示例应报告一组候选条件 `if(!connected) return null`。直接匹配的方法为 `takePhoto`、`recordVideo`，`cachedPreview` 出现在待核对列表中。

如果没有全局 Gradle，也可以从本工具根目录调用你信任的 Gradle Wrapper。将下面的路径替换为对应的本地路径。

```sh
/path/to/gradlew -p "$PWD" prepareMiner
python3 mine.py /path/to/sdk/src/main
```

准备依赖会访问 Maven Central。扫描本身只在本地解析 Kotlin 文件，不构建目标工程，也不调用模型。默认读取 `$GRADLE_USER_HOME` 下的缓存，未设置时使用 `~/.gradle`。报告包含绝对路径和部分源码，分享前请核对。

## 读懂输出

| 字段 | 含义 |
|---|---|
| `guard` | 入口条件和对应动作 |
| `matches` | 直接匹配的函数及位置 |
| `inspect` | 同一范围内未匹配该模式的函数，可能有意例外、委托检查或语义完全不同 |
| `files` | 已扫描的 Kotlin 文件数 |

扫描器用 Kotlin PSI 遍历语法树，比较同一文件、同一声明范围中带函数体的公开函数。只提取开头连续的检查，包括单条返回或抛异常的 if 分支，以及 require、check 等调用。同一写法至少出现两次才列为候选。

## 如何确认一条规则

1. 追到实际调用方和执行点，问清缺少这个条件时究竟会发生什么。
2. 找出最可能推翻假设的合法路径。例如断开设备后读取本地缓存。
3. 用公开接口验证正常行为，再在独立副本中故意添加错误限制。若正确实现通过、错误实现因预期原因失败，保留这条回归测试。

[SKILL.md](SKILL.md) 给编程 Agent 提供了调查流程。运行扫描器不会自动调用该 Skill 或改写目标代码。

## 当前边界

这是一个候选规则发现原型。没有完整的类型、控制流和跨方法语义分析。不同写法可能漏检，同名表达式也可能指向不同对象。未匹配不等于缺陷，扫描结果不能直接用作阻断合并的依据。
