from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field, field_validator
from enum import Enum
import datetime


now = datetime.datetime.now()
current_time = now.strftime("%Y-%m-%d")

app = FastAPI()


# mock data
rooms = [
    {"id": 1, "code": "R101", "name": "Room 101",
        "capacity": 30, "status": "AVAILABLE"},
    {"id": 2, "code": "R102", "name": "Room 102",
        "capacity": 20, "status": "AVAILABLE"},
    {"id": 3, "code": "R103", "name": "Room 103",
        "capacity": 40, "status": "MAINTENANCE"}
]
room_bookings = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date": "2026-07-01",
        "slot": "MORNING"
    }
]

# status


class RoomStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    MAINTENANCE = "MAINTENANCE"
    IN_USE = "IN_USE"


class BookingStatus(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"
# thêm phòng học


class RoomSchema(BaseModel):

    code: str = Field(min_length=1, description="valid room id")
    name: str = Field(min_length=1, description="valid course name")
    capacity: int = Field(ge=1, description="max room capacity")
    status: RoomStatus = Field(
        min_length=1, description="valid room status")

    # ktra t k rỗng
    @field_validator("code", "name", "status")
    @classmethod
    def strip_string(cls, name: str, info) -> str:
        stripped_name = name.strip()
        if not stripped_name:
            raise ValueError(
                f"{info.field_name} must not to be empty or whitespace")
        return stripped_name
    # ktra


class BookingRoomSchema(BaseModel):

    room_id: int = Field(gt=0, description="valid booking roomd id")
    class_name: str = Field(min_length=1, description="valid class name")
    student_count: int = Field(gt=1, description="valid student amount")
    date: datetime.date = Field(
        ge=current_time, description="Định dạng YYYY-MM-DD.")
    slot: BookingStatus = Field(description="input valid slot in time")

    @field_validator("class_name", "slot")
    @classmethod
    def strip_string(cls, value: str, info) -> str:
        strip_value = value.strip()

        if not strip_value:
            raise ValueError(f"{info.field_name} Không được để trống!")

        return strip_value


@app.post("/rooms", tags=["QLP"], status_code=status.HTTP_201_CREATED)
def create_new_room(new_room: RoomSchema):

    # check trùng code
    for r in rooms:

        if r["code"] == new_room.code.upper():
            raise HTTPException(
                status_code=400,
                detail="room code is duplicated"
            )

    new_room_dict = {
        "id": len(rooms) + 1,
        "code": new_room.code.upper(),
        "name": new_room.name.title(),
        "capacity": new_room.capacity,
        "status": new_room.status.upper()
    }

    rooms.append(new_room_dict)

    return {
        "status": "succes",
        "message": "New data created successfully"
    }


# lấy danh sách rooms mở rông
@app.get("/rooms", status_code=status.HTTP_200_OK, tags=["QLP"])
def filter_room(keyword: str | None = None, status: RoomStatus | None = None, min_capacity: int | None = None):

    results = list(rooms)

    if keyword:
        results = [r for r in rooms if r["code"].upper(
        ) == keyword.upper() or keyword.lower() in r["name"].lower()]

    if status:
        results = [r for r in rooms if r["status"] == status.upper()]

    if min_capacity:
        results = [r for r in rooms if r["capacity"] > min_capacity]

    return {
        "message": "Dữ liệu phòng sau khi lọc",
        "data": results
    }

# lấy danh sách phòng chi tiết


@app.get("/rooms/{room_id}", status_code=status.HTTP_200_OK, tags=["QLP"])
def get_room(room_id: int):

    for r in rooms:
        if r["id"] == room_id:

            return {
                "message": "Tìm kiếm thành công",
                "data": r
            }

    return {
        "message": "Không tìm thấy dữ liệu",
        "data": []
    }


@app.put("/rooms/{room_id}", status_code=status.HTTP_200_OK, tags=["QLP"])
def update_room(room_id: int, update_data: RoomSchema):
    # Bước 1: Tìm vị trí phòng học cần sửa
    target_index = -1
    for index, r in enumerate(rooms):
        if r["id"] == room_id:
            target_index = index
            break

    if target_index == -1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found to update"
        )

    # Bước 2: Check bẫy trùng mã code với NHỮNG phòng khác (trừ chính nó)
    for r in rooms:
        if r["id"] != room_id and r["code"] == update_data.code.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New room code is already duplicated with another room"
            )

    # Bước 3: BẪY NÂNG CAO - Kiểm tra sức chứa mới có đủ cho các lớp đang đặt hay không
    for booking in room_bookings:
        if booking["room_id"] == room_id:
            if update_data.capacity < booking["student_count"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot reduce capacity to {update_data.capacity}. Class '{booking['class_name']}' already has {booking['student_count']} students booked in this room."
                )

    # Bước 4: Hợp lệ thì tiến hành ghi đè dữ liệu bằng .model_dump()
    updated_dict = update_data.model_dump()
    rooms[target_index].update({
        "code": updated_dict["code"].upper(),
        "name": updated_dict["name"].title(),
        "capacity": updated_dict["capacity"],
        "status": updated_dict["status"].upper()
    })

    return {
        "status": "success",
        "message": "Room data updated successfully",
        "data": rooms[target_index]
    }


# =====================================================================
# 4. DELETE (Xóa phòng học) -> Phương thức DELETE
# =====================================================================
@app.delete("/rooms/{room_id}", status_code=status.HTTP_200_OK, tags=["QLP"])
def delete_room(room_id: int):
    # Bước 1: Tìm phòng xem có tồn tại không
    target_room = next((r for r in rooms if r["id"] == room_id), None)

    if target_room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found to delete"
        )

    # Bước 2: BẪY NÂNG CAO - Kiểm tra ràng buộc dữ liệu (Data Integrity)
    # Nếu phòng học đang được liên kết giữ lịch đặt -> TUYỆT ĐỐI không cho xóa bậy
    is_room_booked = any(booking["room_id"] ==
                         room_id for booking in room_bookings)

    if is_room_booked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete this room because it currently has active class bookings."
        )

    # Bước 3: An toàn thì thực hiện xóa bằng phương thức remove() hoặc pop()
    rooms.remove(target_room)

    return {
        "status": "success",
        "message": f"Room '{target_room['name']}' has been deleted successfully."
    }


# quản lý bookings
@app.get("/room-bookings", status_code=status.HTTP_201_CREATED, tags=["QLBK"])
def get_bookings_room():

    return {
        "message": "Lấy dữ liệu thành công",
        "data": room_bookings
    }


@app.post("/room-bookings", status_code=status.HTTP_201_CREATED, tags=["QLBK"])
def create_new_bookings(booking_request: BookingRoomSchema):

    target_room = next(
        (r for r in rooms if r["id"] == booking_request.room_id), None)

    #  Kiểm tra 1: room_id phải tồn tại
    if target_room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Phòng học không tồn tại trên hệ thống."
        )

    #  Kiểm tra 2: Phòng phải có status = "AVAILABLE"
    if target_room["status"].upper() != "AVAILABLE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Phòng {target_room['code']} hiện tại không sẵn sàng (Trạng thái: {target_room['status']})."
        )

    #  Kiểm tra 3: student_count không được vượt quá capacity của phòng
    if booking_request.student_count > target_room["capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quá tải sĩ số! Phòng này chỉ chứa tối đa {target_room['capacity']} người (Bạn nhập {booking_request.student_count})."
        )

    # ktra 4 kh đc trùng lịch

    for rb in room_bookings:
        if (
            booking_request.room_id == rb['room_id']
            and str(booking_request.date) == str(rb['date'])
            and booking_request.slot == rb['slot']
        ):
            raise HTTPException(
                status_code=400,
                detail="Lịch đặt đã tồn tại"
            )

    new_booking = {
        "id": len(room_bookings) + 1 if room_bookings else 1,
        "room_id": booking_request.room_id,
        "class_name": booking_request.class_name,
        "student_count": booking_request.student_count,
        "date": str(booking_request.date),
        "slot": booking_request.slot.upper()
    }
    room_bookings.append(new_booking)

    return {
        "status": "success",
        "message": "Đặt phòng học thành công!",
        "data": new_booking
    }
