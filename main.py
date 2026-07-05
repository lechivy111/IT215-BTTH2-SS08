import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

asset_id_counter = 4
allocation_id_counter = 2

class AssetCreateUpdate(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: str

class AllocationCreate(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: str
    duration_months: int = Field(..., ge=1, le=12)

@app.get("/assets")
def get_assets(keyword: Optional[str] = None, status: Optional[str] = None, min_stock: Optional[int] = None):
    results = assets.copy()
    if status:
        results = [a for a in results if a["status"] == status]
    if min_stock is not None:
        results = [a for a in results if a["stock_available"] >= min_stock]
    if keyword:
        k_lower = keyword.lower()
        results = [a for a in results if k_lower in a["serial_number"].lower() or k_lower in a["model"].lower()]
    return results

@app.get("/assets/{asset_id}")
def get_asset_by_id(asset_id: int):
    for a in assets:
        if a["id"] == asset_id:
            return a
    raise HTTPException(status_code=404, detail="Asset not found")

@app.post("/assets")
def create_asset(asset_data: AssetCreateUpdate):
    global asset_id_counter
    if asset_data.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Trạng thái status không hợp lệ.")
    for a in assets:
        if a["serial_number"] == asset_data.serial_number:
            raise HTTPException(status_code=400, detail="Mã serial_number đã tồn tại.")
    new_asset = {
        "id": asset_id_counter,
        "serial_number": asset_data.serial_number,
        "model": asset_data.model,
        "stock_available": asset_data.stock_available,
        "status": asset_data.status
    }
    assets.append(new_asset)
    asset_id_counter += 1
    return new_asset

@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset_data: AssetCreateUpdate):
    if asset_data.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Trạng thái status không hợp lệ.")
    target_asset = None
    for a in assets:
        if a["id"] == asset_id:
            target_asset = a
            break
    if not target_asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    for a in assets:
        if a["serial_number"] == asset_data.serial_number and a["id"] != asset_id:
            raise HTTPException(status_code=400, detail="Mã serial_number đã bị trùng.")
    target_asset["serial_number"] = asset_data.serial_number
    target_asset["model"] = asset_data.model
    target_asset["stock_available"] = asset_data.stock_available
    target_asset["status"] = asset_data.status
    return target_asset

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for i, a in enumerate(assets):
        if a["id"] == asset_id:
            assets.pop(i)
            return {"message": "Xóa tài sản thành công"}
    raise HTTPException(status_code=404, detail="Asset not found")

@app.get("/allocations")
def get_allocations():
    return allocations

@app.post("/allocations")
def create_allocation(alloc_data: AllocationCreate):
    global allocation_id_counter
    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(email_regex, alloc_data.employee_email):
        raise HTTPException(status_code=400, detail="Định dạng employee_email không hợp lệ.")
    target_asset = None
    for a in assets:
        if a["id"] == alloc_data.asset_id:
            target_asset = a
            break
    if not target_asset:
        raise HTTPException(status_code=400, detail="Thiết bị không tồn tại trong danh mục.")
    if target_asset["status"] != "READY":
        raise HTTPException(status_code=400, detail="Thiết bị không ở trạng thái READY để sẵn sàng bàn giao.")
    if alloc_data.allocated_quantity > target_asset["stock_available"]:
        raise HTTPException(status_code=400, detail="Số lượng yêu cầu vượt quá số lượng tồn kho khả dụng.")
    target_asset["stock_available"] -= alloc_data.allocated_quantity
    if target_asset["stock_available"] == 0:
        target_asset["status"] = "ALLOCATED"
    new_alloc = {
        "id": allocation_id_counter,
        "asset_id": alloc_data.asset_id,
        "employee_email": alloc_data.employee_email,
        "allocated_quantity": alloc_data.allocated_quantity,
        "start_date": alloc_data.start_date,
        "duration_months": alloc_data.duration_months
    }
    allocations.append(new_alloc)
    allocation_id_counter += 1
    return new_alloc