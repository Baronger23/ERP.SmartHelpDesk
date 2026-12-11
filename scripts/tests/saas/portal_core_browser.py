"""Final-bundle core journey, real MCP UI writes only; stage checkpoints allow review.

Staff timestamp inputs use the actual tenant server clock, not an artificial
backdate or a relaxed domain rule. Native source refreshes avoid stale Desk form
globals/older success toasts. Password input is never captured.
"""
import argparse
import json
import re
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from portal_browser_tools import PortalBrowser,fixture

p=argparse.ArgumentParser();p.add_argument("--run",required=True);p.add_argument("--stage",required=True,choices=("intake","triage","quote","approve","execution","accept","finish"));args=p.parse_args()
b=PortalBrowser(args.run);tenant=next(t for t in fixture()["tenants"] if t["key"]=="beta");path=b.root/"journey.json"
j=json.loads(path.read_text(encoding="utf8")) if path.exists() else {"tenant":"beta","subject":"P3 FINAL "+args.run.rsplit('-',1)[-1]+" — kiểm tra và khôi phục bơm Beta"}
def save():path.write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
def page(url,context=None):
    out=b.call("new_page",url=url,**({"isolatedContext":context} if context else {}),timeout=20000)
    return int(re.findall(r'^([0-9]+):[^\n]*\[selected\]',out,re.M)[-1])
def capture(page,id,explanation,expected,checks=None):return b.capture(page,id,explanation,expected,checks=checks,document_ids=[j[k] for k in ("request","work_order","estimate","visit") if k in j])
def server_local(page,days=0):
    clock=b.json(page,'async()=>{const r=await fetch("/api/method/smart_helpdesk.portal_workspace.bootstrap",{credentials:"same-origin",cache:"no-store"});const b=await r.json();return {time:b.message.observed_at,zone:b.message.timezone}}')
    return (datetime.fromisoformat(clock["time"]).astimezone(ZoneInfo(clock["zone"]))+timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
def native_result(page,label,doctype):
    b.click(page,'button "Ghi nhận"');b.wait(page,"Đã ghi nhận: "+label)
    url=b.json(page,'()=>location.href')
    if "/desk/"+doctype.lower().replace(" ","-")+"/" not in url:raise RuntimeError("Unexpected native result route")
    b.navigate(page,url) # normal canonical refresh, not an API mutation
    return b.state(page)
def native_open(page,doctype,name):
    b.navigate(page,tenant["url"]+"/desk/"+doctype.lower().replace(" ","-")+"/"+name)
    state=b.state(page)
    if state["doctype"]!=doctype or state["name"]!=name:raise RuntimeError("Native source mismatch")

if args.stage=="intake":
    if path.exists():raise RuntimeError("Do not replay completed intake; use the recorded checkpoint")
    customer=page(tenant["url"]+"/portal/","p3-final-customer-"+args.run.rsplit('-',1)[-1]);j["customer_page"]=customer;save();b.call("emulate",pageId=customer,viewport="1440x1000x1");b.wait(customer,"Chào mừng trở lại")
    capture(customer,"core-01-login","Khách mở Portal Beta đúng canonical host trước đăng nhập.",["Chào mừng trở lại"])
    b.login(customer,tenant,"approver");b.wait(customer,"Yêu cầu gần đây");capture(customer,"core-02-dashboard","Khách thấy dashboard thật của Beta, độc lập tenant Alpha.",["P3 beta","Yêu cầu gần đây"])
    b.click(customer,'link "Tạo yêu cầu"');b.wait(customer,"Hiện tượng / nội dung cần hỗ trợ");b.fill(customer,'textbox "Hiện tượng / nội dung cần hỗ trợ"',j["subject"])
    capture(customer,"core-03-intake-filled","Khách chọn thiết bị Beta và kiểm nội dung trong giới hạn schema140 ký tự.",[j["subject"],"P3 beta Pump A","140 ký tự"])
    b.click(customer,'button "Kiểm tra và gửi yêu cầu"');capture(customer,"core-04-intake-confirm","Khách xác nhận gửi yêu cầu; tiếp theo dùng double-click thật để kiểm busy guard.",["Gửi yêu cầu bảo trì?",j["subject"]])
    b.call("click",pageId=customer,uid=b.uid(customer,'button "Xác nhận gửi"'),dblClick=True);b.wait(customer,"Tiến độ hiện tại");b.wait(customer,"Tiếp nhận yêu cầu")
    j["request"]=b.json(customer,'()=>location.pathname.split("/").at(-1)');j["bundle_entry"]=b.json(customer,'()=>document.querySelector("script[type=module]").getAttribute("src")');save()
    capture(customer,"core-05-received","Double-click chỉ đưa tới một mã yêu cầu; timeline dùng sự kiện backend.",[j["request"],"Đã tiếp nhận","Tiếp nhận yêu cầu"])
    staff=page(tenant["url"]+"/login?redirect-to=%2Fdesk","p3-final-beta-staff-"+args.run.rsplit('-',1)[-1]);j["staff_page"]=staff;save();b.call("emulate",pageId=staff,viewport="1440x1000x1");b.wait(staff,"Sign In")
    capture(staff,"core-06-staff-login","Nhân viên đăng nhập Desk trong context riêng, không proxy quyền cho khách.",["Sign In"])
    account=tenant["accounts"]["staff"];b.fill(staff,'textbox "Email"',account["email"]);b.fill(staff,'textbox "Password"',account["password"]);b.click(staff,'button "Continue"');b.wait(staff,account["email"])
    native_open(staff,"SHD Request",j["request"]);capture(staff,"core-07-native-request","Desk nhận đúng yêu cầu khách vừa tạo trên React.",[j["subject"],j["request"]]);save()
elif args.stage=="triage":
    staff=j["staff_page"];b.actor="staff / beta";native_open(staff,"SHD Request",j["request"])
    b.open_command(staff,"Phân loại và xác nhận quyền lợi");b.native_fill(staff,{"reason":"P3 final xác nhận phạm vi hợp đồng và thiết bị Beta","owner":tenant["accounts"]["staff"]["email"],"agreement":tenant["scopes"][0]["agreement"]})
    capture(staff,"core-08-triage-filled","Nhân viên xác nhận hợp đồng, mức ưu tiên và người phụ trách trước ghi.",["P3 final xác nhận",tenant["scopes"][0]["agreement"]])
    state=native_result(staff,"Phân loại và xác nhận quyền lợi","SHD Request");capture(staff,"core-09-triaged","Backend tính SLA và phân loại bằng command hiện tại.",["Đã phân loại","Hạn phản hồi","Hạn khôi phục"],{"ready":state["status"]=="Ready"})
    b.open_command(staff,"Ghi phản hồi khách");b.native_fill(staff,{"response":"P3 final đã phản hồi khách và chuẩn bị kiểm tra bơm Beta.","occurred_at":server_local(staff)})
    capture(staff,"core-10-response-filled","Nhân viên ghi nội dung phản hồi cùng thời gian thực lấy từ server.",["P3 final đã phản hồi","Thời điểm thực tế"]);native_result(staff,"Ghi phản hồi khách","SHD Request")
    capture(staff,"core-11-response-recorded","Lần phản hồi đầu tiên được lưu vào hồ sơ.",["Đã phản hồi lúc"])
    b.open_command(staff,"Tạo gói công việc");b.native_fill(staff,{"scope_text":"P3 FINAL kiểm tra và khôi phục áp suất bơm Beta"})
    capture(staff,"core-12-package-filled","Nhân viên lập gói bắt buộc cho nguồn incident của yêu cầu.",["P3 FINAL kiểm tra","Bắt buộc để khôi phục"])
    state=native_result(staff,"Tạo gói công việc","SHD Work Order");j["work_order"]=state["name"];save();capture(staff,"core-13-package-created","Desk tạo đúng Work Order Planned và giữ nguồn.",[j["work_order"]],{"planned":state["status"]=="Planned","required":state["required_for_restoration"]==1})
elif args.stage=="quote":
    staff=j["staff_page"];b.actor="staff / beta";native_open(staff,"SHD Work Order",j["work_order"])
    b.open_command(staff,"Lập dự toán phát sinh");b.click(staff,'button "Add row"');b.native_fill(staff,{"item":"P3-SERVICE","quantity":"1","rate":"125000","expires_at":server_local(staff,days=2)})
    capture(staff,"core-14-quote-filled","Nhân viên lập125.000 VND cho một dịch vụ và thời hạn tương lai.",["P3-SERVICE","125", "VND"])
    state=native_result(staff,"Lập dự toán phát sinh","SHD Estimate");j["estimate"]=state["name"];save();capture(staff,"core-15-quote-created","Dự toán chờ duyệt thật được tạo trong Desk.",[j["estimate"],"VND"],{"awaiting":state["status"]=="Awaiting approval"})
    customer=j["customer_page"];b.actor="approver / beta";b.click(customer,'button "Tải lại hồ sơ"');b.wait(customer,"Duyệt chi phí");capture(customer,"core-16-customer-quote","Khách nhận đúng dự toán, giá bán và capability server.",["125.000","VND",j["estimate"],"Duyệt chi phí"])
elif args.stage=="approve":
    customer=j["customer_page"];b.actor="approver / beta";b.click(customer,'button "Duyệt chi phí"');b.fill(customer,'textbox "Lý do quyết định"',"P3 final đồng ý dự toán kiểm tra bơm Beta.");b.click(customer,'checkbox "Tôi đã kiểm tra nội dung và xác nhận quyết định này."')
    capture(customer,"core-17-approve-confirm","Khách xác nhận nội dung và số tiền trước quyết định có binding hash.",["Xác nhận duyệt chi phí","P3 final đồng ý","checked"]);b.click(customer,'button "Xác nhận quyết định"');b.wait(customer,"Đã duyệt");b.wait(customer,"Duyệt dự toán");capture(customer,"core-18-approved","Duyệt thành công và timeline ghi sự kiện thật.",["Đã duyệt","Duyệt dự toán"])
    staff=j["staff_page"];b.actor="staff / beta";native_open(staff,"SHD Estimate",j["estimate"]);capture(staff,"core-19-desk-approved","Desk đọc cùng quyết định do khách ghi qua React.",[j["estimate"]],{"approved":b.state(staff)["status"]=="Approved"})
elif args.stage=="execution":
    staff=j["staff_page"];b.actor="staff / beta";native_open(staff,"SHD Work Order",j["work_order"])
    tomorrow=server_local(staff,days=int(args.run.rsplit('-',1)[-1]))[:10];b.open_command(staff,"Phân công kỹ thuật viên");b.native_fill(staff,{"technician":tenant["accounts"]["staff"]["email"],"required_skill":"P3-maintenance","starts_at":tomorrow+" 10:00:00","ends_at":tomorrow+" 10:30:00"})
    capture(staff,"core-20-assignment-filled","Lịch synthetic riêng không trùng; KTV có đúng kỹ năng và availability.",["P3-maintenance",tomorrow+" 10:00:00",tomorrow+" 10:30:00"]);state=native_result(staff,"Phân công kỹ thuật viên","SHD Work Order");capture(staff,"core-21-assigned","Phân công giữ kiểm revision và kiểm lịch native.",[j["work_order"]],{"assigned":state["status"]=="Assigned"})
    b.open_command(staff,"Bắt đầu lượt tác nghiệp");b.native_fill(staff,{"occurred_at":server_local(staff)});capture(staff,"core-22-start-filled","KTV bắt đầu lượt sau approval/material checks; thời điểm là server clock thật.",["Bắt đầu lượt tác nghiệp","Thời điểm thực tế"]);state=native_result(staff,"Bắt đầu lượt tác nghiệp","SHD Visit");j["visit"]=state["name"];save();capture(staff,"core-23-visit-started","Backend tạo lượt thực hiện thật.",[j["work_order"]],{"started":state["status"]=="Started"})
    b.open_command(staff,"Kết thúc lượt tác nghiệp");b.native_fill(staff,{"outcome":"P3 FINAL kiểm tra bơm Beta hoàn tất, vận hành ổn định.","evidence":"P3 synthetic: đo áp suất3 bar ổn định.","occurred_at":server_local(staff)});capture(staff,"core-24-finish-filled","KTV ghi kết quả và bằng chứng trước khi hoàn tất lượt.",["P3 FINAL kiểm tra bơm Beta hoàn tất","3 bar"]);state=native_result(staff,"Kết thúc lượt tác nghiệp","SHD Visit");capture(staff,"core-25-visit-completed","Lượt hoàn tất trước xác nhận khôi phục.",[j["visit"]],{"completed":state["status"]=="Completed"})
    native_open(staff,"SHD Work Order",j["work_order"]);b.open_command(staff,"Xác nhận khôi phục");b.native_fill(staff,{"criteria":"P3 FINAL áp suất ổn định sau kiểm tra.","occurred_at":server_local(staff)});b.click(staff,'button "Add row"');b.native_fill(staff,{"metric":"P3 áp suất thử","value":"3","unit":"bar"})
    capture(staff,"core-26-restore-filled","KTV kiểm tiêu chí và số đo trước khi khôi phục.",["P3 FINAL áp suất","P3 áp suất thử","bar"]);state=native_result(staff,"Xác nhận khôi phục","SHD Work Order");capture(staff,"core-27-restored","Work Order hoàn tất kỹ thuật qua command và projection thực.",[j["work_order"]],{"technically_complete":state["status"]=="Technically complete"})
    customer=j["customer_page"];b.actor="approver / beta";b.click(customer,'button "Tải lại hồ sơ"');b.wait(customer,"Nghiệm thu công việc");capture(customer,"core-28-customer-restored","Khách nhận tiến độ kỹ thuật và hành động nghiệm thu đúng quyền.",["Đã khôi phục","Hoàn tất lượt thực hiện","Nghiệm thu công việc"])
elif args.stage=="accept":
    customer=j["customer_page"];b.actor="approver / beta";b.click(customer,'button "Nghiệm thu công việc"');b.fill(customer,'textbox "Ghi nhận nghiệm thu"',"P3 final đã kiểm tra bơm Beta ổn định, đồng ý nghiệm thu.");b.click(customer,'checkbox "Tôi đã kiểm tra nội dung và xác nhận quyết định này."');capture(customer,"core-29-accept-confirm","Khách ghi bằng chứng và xác nhận nghiệm thu.",["Xác nhận nghiệm thu","P3 final đã kiểm tra","checked"]);b.click(customer,'button "Xác nhận quyết định"');b.wait(customer,"Khách đã nghiệm thu");b.wait(customer,"Khách hàng nghiệm thu");capture(customer,"core-30-accepted","Backend ghi acceptance; Portal tải lại trạng thái và timeline.",["Đã nghiệm thu","Khách đã nghiệm thu","Khách hàng nghiệm thu"])
    staff=j["staff_page"];b.actor="staff / beta";native_open(staff,"SHD Work Order",j["work_order"]);capture(staff,"core-31-desk-accepted","Desk đọc cùng kết quả nghiệm thu của khách.",[j["work_order"]],{"accepted":b.state(staff)["status"]=="Customer accepted"})
    b.click(customer,'link "Lịch sử dịch vụ"');b.wait(customer,j["subject"]);capture(customer,"core-32-history","Hồ sơ đã nghiệm thu nằm trong lịch sử dịch vụ scoped.",[j["subject"],"Đã nghiệm thu"])
elif args.stage=="finish":
    b.source_manifest("end");start=json.loads((b.root/"source-manifest-start.json").read_text());end=json.loads((b.root/"source-manifest-end.json").read_text())
    if start["source_sha256"]!=end["source_sha256"] or start["bundle_sha256"]!=end["bundle_sha256"]:raise RuntimeError("Source/bundle changed during final core journey")
    j["final_source_stable"]=True;save();print("FINAL_CORE_SOURCE_AND_BUNDLE_STABLE",flush=True)
