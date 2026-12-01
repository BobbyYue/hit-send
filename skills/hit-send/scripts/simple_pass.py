"""A deliberately small positive grammar, not a classifier for general prose."""
import json
import re


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate field")
        obj[key] = value
    return obj


def load(raw):
    return json.loads(raw, object_pairs_hook=unique)


# Match a single completed predicate about an ordinary shared artifact, not
# arbitrary prose ending in a completion verb ("批准付款", for example).
ITEM = r"(?:文件|附件|链接|表格|图片|截图|文档|应用|样本|记录|材料|草稿|表单)"
DONE = r"(?:重新)?(?:添加|上传|下载|收到|更新|记录|保存|提交|归档|整理|完成)"
EN_ITEM = r"(?:the |your |my )?(?:files?|attachments?|links?|spreadsheets?|images?|notes?|forms?|drafts?|samples?|records?)"
EN_DONE = r"(?:received|saved|added|uploaded|downloaded|updated|filed|recorded|completed)"
NUMBER = r"(?:[1-9][0-9]{0,2}(?:,[0-9]{3})+|0|[1-9][0-9]{0,8})"
PERCENT = r"(?:100(?:\.0+)?|(?:0|[1-9][0-9]?)(?:\.[0-9]+)?)%"
VALUE = rf"(?:{PERCENT}|{NUMBER}(?:\.[0-9]+)?(?: ?(?:秒|分钟|毫秒|ms|MB|GB))?|零)"
UNIT = r"(?:条|份|项|个|张|名|组|次|行|列|页|件|类)"
NOUN = r"(?:记录|样本|文件|用户|任务|附件|表格|数据|图片|材料|文档)"
METRIC = r"(?:命中率|通过率|完成率|重复率|数量|总量|次数|行数|收入|时长|耗时|延迟|大小|均值|占比|长度|容量|比例)"
# Optional shared label(s) are whole short tokens, not an open sentence prefix.
# At delivery each must be in the request or be a compact measurement identifier.
QUALIFIER = r"(?:[A-Za-z][A-Za-z0-9]{0,9}|[\u4e00-\u9fff]{1,4})"
MEASURE = rf"(?P<labels>(?:{QUALIFIER} ){{0,2}})(?:平均|总体|样本|累计|缓存)?{METRIC} ?(?:为|是|：) ?{VALUE}"
POPULATION = rf"(?:在 ?)?{NUMBER} ?{UNIT}[\u4e00-\u9fff]{{0,2}}{NOUN}中[，,] ?"
SUBSET = rf"{PERCENT} ?(?:的)?"
EN_NOUN = r"(?:records?|samples?|rows?|files?|items?|entries|pages?|users?|tasks?)"
RULES = {
    "acknowledgement": (
        rf"(?:{ITEM} ?)?(?:已(?:经)?{DONE}|收到了?|{DONE}(?:好了|完毕))",
        rf"(?:已(?:经)?)?收到(?:了)?{ITEM}了?",
        rf"(?:(?:i |we )?{EN_DONE}(?: {EN_ITEM})?|{EN_ITEM} (?:(?:was |were |has been |have been )?{EN_DONE}))",
    ),
    "count": (
        rf"(?:本次|这次|本轮|这批)?(?:一共|共计|总计|合计|共) ?{NUMBER} ?{UNIT}(?:{NOUN})?",
        rf"(?:total(?: of|:)? |in total, ){NUMBER} {EN_NOUN}|{NUMBER} {EN_NOUN} in total",
    ),
    "observation": (
        rf"(?:{POPULATION})?{MEASURE}",
        rf"{POPULATION}{SUBSET}(?:{MEASURE}|(?:{NOUN})?(?:为空|非空|有效|重复|已完成))",
        rf"(?:of|among) {NUMBER} {EN_NOUN}, {PERCENT} (?:were|are) (?:empty|present|complete|missing|valid)",
        rf"(?:the )?(?:count|size|latency|duration|length|rate) (?:was|is) {VALUE}",
    ),
}
FORMS = {kind: tuple(re.compile(p, re.I | re.ASCII) for p in patterns) for kind, patterns in RULES.items()}
# Free noun slots occur only in metric observations. Reject clause connectives,
# uncertainty, action, evaluation, private data, timing and promises there.
CAUTION = re.compile(
    r"请|麻烦|需要|应该|必须|建议|务必|保证|承诺|预计|估计|可能|如果|若|因为|所以|但|而且|以及|"
    r"明天|下周|之前|截至|截止|到期|届时|即将|将要|将会|将于|将达|将为|将是|会在|会有|尽快|"
    r"(?:将|会)(?:为|是|达|到|按|由|把)|风险|异常|故障|泄露|敏感|权限|授权|审批|个人|"
    r"薪资|工资|密码|密钥|手机号|身份证|客户名|名单|付款|账单|同意|拒绝|公开|转发|外发|"
    r"不知道|不确定|意味着|证明|导致|说明|我|你|他|她|说|希望|觉得|负责|通知"
)


def shape(source, prompt=""):
    if not isinstance(source, str) or not 0 < len(source) <= 100 or CAUTION.search(source):
        return None
    # Match the original, stripping only one terminal declarative mark for
    # recognition. Exact byte equality at delivery does not use this view.
    text = source[:-1] if source.endswith(("。", ".")) else source
    for kind, patterns in FORMS.items():
        for pattern in patterns:
            match = pattern.fullmatch(text)
            if match:
                labels = (match.groupdict().get("labels") or "").split()
                if all(label not in {"将", "会"} and
                       (label in prompt or re.fullmatch(r"[A-Za-z]{1,3}[0-9]{1,3}", label)) for label in labels):
                    return kind
    return None


def candidate(text):
    return {"decision": "pass", "revised_text": text, "recommended_label": "原文",
            "alternatives": [], "summary": "可以直接发。", "findings": [], "channel_advice": ""}


def eligible(payload, source, request):
    if (not isinstance(request, dict) or set(request) != {"task", "scope", "intent", "prompt"}
            or request["task"] != "check-original" or request["scope"] != "shared-low-risk-preview"
            or not isinstance(request["prompt"], str) or not request["prompt"].strip()
            or len(source) > 100 or payload != candidate(source)):
        return False
    kind = shape(source, request["prompt"])
    return kind is not None and request["intent"] == ("acknowledgement" if kind == "acknowledgement" else "observation")


def template(binding):
    return {"profile": "exact-copy-v1", "artifact_binding": binding,
            "fact_intent": "PENDING", "privacy_authority": "PENDING", "context_cue": ""}


def validate(payload, source, request, review, binding):
    if not eligible(payload, source, request) or not isinstance(review, dict):
        return False
    cue = review.get("context_cue")
    expected = dict(template(binding), fact_intent=shape(source, request["prompt"]),
                    privacy_authority="appropriate-for-known-recipient-preview-only", context_cue=cue)
    return (review == expected and isinstance(cue, str) and any(c.isalnum() for c in cue)
            and cue in request["prompt"])
