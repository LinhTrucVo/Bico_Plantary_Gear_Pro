# Báo cáo thử tổ hợp

Script này không chạy trong pytest hay `gearbox check`. Chỉ chạy khi cần thử tổ hợp mới.

- Số tổ hợp: 2
- Lắp được: 2
- Lỗi: 0
- Tối ưu trong số lắp được: 2

| Tổ hợp | Kết quả | Kích thước | Layout | Kinh phí / tối ưu |
|---|---|---|---|---|
| `module=1, motor=nema17, tooth=spur, ratio=4.5, output_support=6908, planet_support=bearing` | OK | thân Ø75.0, cao 37.9 mm, răng 16/20/56 | NEMA17 42.3 mm, thân dư 32.7 mm | tối ưu (vòng bi): ổn về tỷ số, kiểu răng, module và thân so với motor |
| `module=1, motor=nema17, tooth=spur, ratio=4.5, output_support=bushing, planet_support=bearing` | OK | thân Ø75.0, cao 37.9 mm, răng 16/20/56 | NEMA17 42.3 mm, thân dư 32.7 mm | tối ưu (bạc đồng): ổn về tỷ số, kiểu răng, module và thân so với motor |
