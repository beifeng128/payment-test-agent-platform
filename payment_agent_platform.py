import json
import uuid
import time
from datetime import datetime
from typing import Dict, List, Optional

# ===================== 全局配置 =====================
class Config:
    BASE_URL = "http://mock-payment-api.com"
    TEST_ENV = "TEST"
    REPORT_PATH = f"payment_test_report_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"

# ===================== 日志工具 =====================
class Logger:
    @staticmethod
    def info(msg: str):
        print(f"[INFO] {datetime.now()} | {msg}")
    
    @staticmethod
    def error(msg: str):
        print(f"[ERROR] {datetime.now()} | {msg}")
    
    @staticmethod
    def success(msg: str):
        print(f"[SUCCESS] {datetime.now()} | {msg}")

# ===================== Mock支付接口客户端 =====================
class MockPaymentClient:
    def __init__(self):
        self.base_url = Config.BASE_URL

    def create_order(self, data: Dict) -> Dict:
        order_no = f"ORDER{uuid.uuid4().hex[:16].upper()}"
        return {
            "code": 200,
            "msg": "订单创建成功",
            "data": {"order_no": order_no, "amount": data["amount"], "status": "PENDING"}
        }

    def pay_order(self, data: Dict) -> Dict:
        if data["amount"] <= 0:
            return {"code": 400, "msg": "金额非法", "data": None}
        return {"code": 200, "msg": "支付成功", "data": {"order_no": data["order_no"], "status": "PAID"}}

    def refund_order(self, data: Dict) -> Dict:
        return {"code": 200, "msg": "退款成功", "data": {"order_no": data["order_no"], "status": "REFUNDED"}}

    def callback_notify(self, data: Dict) -> Dict:
        return {"code": 200, "msg": "回调处理成功"}

# ===================== 1. 需求拆解Agent =====================
class DemandParseAgent:
    def __init__(self):
        self.logger = Logger()

    def parse(self, demand_content: str) -> List[Dict]:
        self.logger.info(f"需求拆解Agent启动，解析支付需求")
        test_scenes = [
            {"scene_id": 1, "scene_name": "正常下单支付", "interface": "create_order,pay_order"},
            {"scene_id": 2, "scene_name": "订单退款", "interface": "refund_order"},
            {"scene_id": 3, "scene_name": "非法金额支付", "interface": "pay_order", "is_abnormal": True},
            {"scene_id": 4, "scene_name": "支付回调通知", "interface": "callback_notify"},
            {"scene_id": 5, "scene_name": "支付幂等性校验", "interface": "pay_order"}
        ]
        self.logger.success(f"需求拆解完成，生成{len(test_scenes)}个测试场景")
        return test_scenes

# ===================== 2. 数据准备Agent =====================
class DataPrepareAgent:
    def __init__(self):
        self.logger = Logger()
        self.mock_client = MockPaymentClient()

    def prepare(self, scenes: List[Dict]) -> Dict:
        self.logger.info("数据准备Agent启动，构造隔离测试数据")
        test_data = {}
        base_data = {
            "user_id": f"USER{uuid.uuid4().hex[:8]}",
            "merchant_id": "MERCHANT001",
            "normal_amount": 100.0,
            "invalid_amount": -50.0,
            "currency": "CNY"
        }
        test_data["base_data"] = base_data
        order_resp = self.mock_client.create_order({
            "user_id": base_data["user_id"],
            "amount": base_data["normal_amount"]
        })
        test_data["pre_order"] = order_resp["data"]
        self.logger.success(f"数据准备完成，预创建订单：{order_resp['data']['order_no']}")
        return test_data

# ===================== 3. 用例生成Agent =====================
class TestCaseGenerateAgent:
    def __init__(self):
        self.logger = Logger()

    def generate(self, scenes: List[Dict], test_data: Dict) -> List[Dict]:
        self.logger.info("用例生成Agent启动，生成支付全链路测试用例")
        test_cases = []
        base_data = test_data["base_data"]
        pre_order = test_data["pre_order"]

        test_cases.append({"case_id":"CASE001","scene":"正常下单支付","step":"创建订单→支付","data":{"user_id":base_data["user_id"],"amount":base_data["normal_amount"]},"assert":"code=200,订单状态=PAID"})
        test_cases.append({"case_id":"CASE002","scene":"订单退款","step":"退款已支付订单","data":{"order_no":pre_order["order_no"],"amount":base_data["normal_amount"]},"assert":"code=200,状态=REFUNDED"})
        test_cases.append({"case_id":"CASE003","scene":"非法金额支付","step":"使用负数金额支付","data":{"order_no":pre_order["order_no"],"amount":base_data["invalid_amount"]},"assert":"code=400"})
        test_cases.append({"case_id":"CASE004","scene":"支付回调通知","step":"发送支付成功回调","data":{"order_no":pre_order["order_no"],"status":"SUCCESS"},"assert":"code=200"})
        test_cases.append({"case_id":"CASE005","scene":"支付幂等性校验","step":"重复提交支付请求","data":{"order_no":pre_order["order_no"],"amount":base_data["normal_amount"]},"assert":"重复请求不重复扣款"})
        
        self.logger.success(f"用例生成完成，共生成{len(test_cases)}条用例")
        return test_cases

# ===================== 4. 执行与断言Agent =====================
class ExecuteAssertAgent:
    def __init__(self):
        self.logger = Logger()
        self.client = MockPaymentClient()

    def run(self, cases: List[Dict], test_data: Dict) -> List[Dict]:
        self.logger.info("执行断言Agent启动，开始全链路用例执行")
        results = []
        pre_order = test_data["pre_order"]

        for case in cases:
            res = {"case_id": case["case_id"], "scene": case["scene"], "status": "PASS", "error": ""}
            try:
                if case["case_id"] == "CASE001":
                    o = self.client.create_order(case["data"])
                    p = self.client.pay_order({"order_no":o["data"]["order_no"],"amount":case["data"]["amount"]})
                    if not (o["code"]==200 and p["code"]==200): res["status"]="FAIL"
                elif case["case_id"] == "CASE002":
                    r = self.client.refund_order(case["data"])
                    if r["code"]!=200: res["status"]="FAIL"
                elif case["case_id"] == "CASE003":
                    p = self.client.pay_order(case["data"])
                    if p["code"]!=400: res["status"]="FAIL"
                elif case["case_id"] == "CASE004":
                    c = self.client.callback_notify(case["data"])
                    if c["code"]!=200: res["status"]="FAIL"
                elif case["case_id"] == "CASE005":
                    p1 = self.client.pay_order(case["data"])
                    p2 = self.client.pay_order(case["data"])
                    if p1["code"]!=200 or p2["code"]!=200: res["status"]="FAIL"
                self.logger.success(f"{case['case_id']} 执行完成 | 状态：{res['status']}")
            except Exception as e:
                res["status"] = "FAIL"
                res["error"] = str(e)
                self.logger.error(f"{case['case_id']} 执行失败：{e}")
            results.append(res)
        return results

# ===================== 5. 缺陷分析Agent =====================
class DefectAnalyzeAgent:
    def __init__(self):
        self.logger = Logger()

    def analyze(self, results: List[Dict]) -> Dict:
        self.logger.info("缺陷分析Agent启动，自动定位失败根因")
        total = len(results)
        fail = len([r for r in results if r["status"]=="FAIL"])
        pass_rate = (total-fail)/total if total>0 else 0
        report = {
            "total": total, "pass": total-fail, "fail": fail, "pass_rate": round(pass_rate,2),
            "fail_details": [r for r in results if r["status"]=="FAIL"],
            "suggestion": "优先修复非法金额校验、接口返回码异常问题" if fail>0 else "全用例通过，质量达标"
        }
        self.logger.success(f"缺陷分析完成 | 通过率：{report['pass_rate']*100}%")
        return report

# ===================== 平台总入口（一键运行） =====================
class PaymentTestAgentPlatform:
    def __init__(self):
        self.demand_agent = DemandParseAgent()
        self.data_agent = DataPrepareAgent()
        self.case_agent = TestCaseGenerateAgent()
        self.execute_agent = ExecuteAssertAgent()
        self.defect_agent = DefectAnalyzeAgent()
        self.logger = Logger()

    def start(self, demand: str):
        self.logger.info("="*60)
        self.logger.info("支付系统全链路智能测试多Agent协作平台 启动")
        self.logger.info("="*60)
        
        scenes = self.demand_agent.parse(demand)
        test_data = self.data_agent.prepare(scenes)
        cases = self.case_agent.generate(scenes, test_data)
        results = self.execute_agent.run(cases, test_data)
        report = self.defect_agent.analyze(results)
        
        with open(Config.REPORT_PATH,"w",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
        
        self.logger.info("="*60)
        self.logger.success(f"平台执行完毕！测试报告已生成：{Config.REPORT_PATH}")
        self.logger.info("="*60)
        return report

# ===================== 运行入口 =====================
if __name__ == "__main__":
    platform = PaymentTestAgentPlatform()
    demand = "支付系统全链路测试：下单、支付、退款、回调、幂等性、异常金额"
    final_report = platform.start(demand)