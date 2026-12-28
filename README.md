# trackmotif-lab

Census chính xác (exact `Fraction`, thư viện chuẩn thuần) về tổng quát
hoá tổ hợp khi bay qua chuỗi cổng (gate track) bằng primitive ngắn,
lấy cảm hứng từ arXiv:2612.38358 *"TrackMotif: Compositional
Generalization for Visual Navigation on Nano-Quadrotors"* (Ege Yuceel,
Abhishek Pai, Teodor Tchalakov, Sayan Mitra; nộp 23/12/2026).

> Chỉ đọc abstract. Abstract nói: policy quadrotor hiện bay track cổng
> ngang nhà vô địch người, nhưng track mới vẫn cần huấn luyện lại hoặc
> vận tốc/tư thế thật từ motion capture. TrackMotif bay track chưa
> thấy mà không ước lượng trạng thái: chỉ camera đơn sắc + gyroscope
> trên nano-quadrotor. Giả thuyết: huấn luyện trên họ primitive cố
> định — chuỗi ngắn 2–3 cổng — đủ để bay mọi track ghép từ primitive
> cùng họ, vì policy chỉ nhìn vài cổng kế tiếp nên đầu vào trên
> primitive gần giống đoạn tương ứng của track đầy đủ. Policy học
> manoeuvre trên primitive, khi bay ghép lại theo layout track cho
> trước và một learned switch chuyển cổng khi đã qua cổng hiện tại.
> Kết quả: thành công 100% (190/190 cổng) qua 40 trial trên mọi track
> chưa thấy, tốc độ tới 2,8 m/s, chạy hoàn toàn onboard; giới hạn
> tổng quát hoá được dò trong mô phỏng, lỗi truy về đoạn ngoài phân
> phối (OOD) và trạng thái không phân biệt được. Lab này **không** tái
> lập policy/mô hình/số đo gốc.

## Mô hình tự hình thức hoá

Track = chuỗi thay đổi hướng ("turn") giữa các cổng liên tiếp.
Primitive = cửa sổ 2 hoặc 3 turn; track được *phủ* bởi họ primitive
khi mọi cửa sổ của nó thuộc họ. Hai bảng chữ: T5 = {−2..2} đơn vị
45° với primitive khả thi khi |tổng turn| ≤ 2 (net ≤ 90°); A3 =
{−1,0,1} đơn vị 90° với |tổng| ≤ 1. Đếm track phủ bằng DP trên hậu tố
cửa sổ (exact cho track dài tuỳ ý). Kèm: phủ theo k primitive
(greedy + tối ưu exact k ≤ 6 bằng bitmask), aliasing khi không quan
sát vận tốc, lỗi learned switch (độc lập + Markov có hồi phục),
cổng nhiễu (distractor), khung hình/cổng và độ trễ, trôi hướng,
turn OOD. Mọi số là `Fraction` chính xác trừ chỗ ghi rõ float;
fps = 15 là giả định của lab, không phải số của bài báo.

## Phát hiện chính (kiểm chứng bằng test + benchmark)

- **Họ primitive rộng nhưng track dài bị lọc mũ**: primitive khả thi
  19/25 (cặp) và 85/125 (bộ ba) trên T5, nhưng tỉ lệ track phủ tụt
  theo mũ: bộ ba m=6 còn 911/3125 ≈ 29,2%, m=12 còn
  12969769/244140625 ≈ 5,3%; tốc độ tăng trưởng ≈ 3,77/turn so với
  5 của không gian đầy đủ.
- **Giao nhau cặp/bộ ba tại m=6**: track ngắn bộ ba phủ hơn (m=3:
  85 > 75; m=5: 1209 > 1161) vì chỉ một cửa sổ bị ràng buộc; từ m=6
  ràng buộc cặp yếu hơn và phủ hơn (4569 > 4555; m=12: ≈6,9% so
  ≈5,3%). Primitive dài hơn không đơn điệu tốt hơn — phụ thuộc độ
  dài track.
- **Phủ tổ hợp là ngưỡng, không tuyến tính**: trên A3 track 6 turn
  (729 track, 27 bộ ba), chọn k bộ ba tốt nhất chỉ phủ 1 (k=1), 4
  (k=3), 26 (k=6), 72 (k=9), 116 (k=12), 239 (k=17), 396 (k=21),
  648 (k=26) — vì track chỉ tính khi *mọi* bộ ba của nó đều có trong
  họ. Greedy trùng tối ưu exact tới k=6. Họ đối xứng |net| ≤ 1 (19
  bộ ba) phủ 239/729 ≈ 32,8%, ngang greedy k=17; nới |net| ≤ 2 (25
  bộ ba) phủ 569/729 ≈ 78,1%.
- **Ghép nối không chồng lấp rộng hơn cửa sổ trượt**: ghép hai
  primitive bộ ba T5 cho 85² = 7225 chuỗi 6 turn (289/625 = 46,2%
  không gian) so với 4555 chuỗi mà mọi cửa sổ trượt đều khả thi —
  biên ghép là nơi giả thuyết "đầu vào giống nhau" yếu nhất.
- **Không quan sát vận tốc thì aliasing toàn phần**: offset cổng
  o ∈ {−R..R}, vận tốc ngang ẩn v, hành động tối ưu clamp(o−v):
  mọi lớp quan sát đều mơ hồ, policy đa số đúng 5/9 (R=1), 11/25
  (R=2), 19/49 (R=3) — càng mịn càng tệ. Thêm dấu vận tốc kiểu
  gyroscope nâng lên 19/25 (R=2) và 31/49 (R=3): gyro không phải
  phụ kiện, nó gỡ đúng phần mơ hồ nguy hiểm nhất.
- **Switch lỗi 5% đã giết track dài nếu không hồi phục**: không lỗi
  nào qua 19 cổng chỉ (19/20)^19 ≈ 37,7%; lỗi 1/10 còn ≈13,5%.
  Markov cho phép lệch ±1 cổng rồi hồi phục: sống sót qua 19 cổng
  ≈68,0% ở p=1/10 (nhưng chỉ ≈29,9% kết thúc đúng offset 0) — hồi
  phục cứu chuyến bay, không cứu thứ tự cổng.
- **Cổng nhiễu cần layout**: không gợi ý layout, xác suất nhắm đúng
  cổng là 1/(D+1) với D cổng nhiễu; gợi ý đúng q=4/5 nâng D=3 từ
  1/4 lên 17/20. Layout cho trước trong abstract gánh phần việc
  này.
- **Tốc độ ăn khung hình**: ở 2,8 m/s và fps giả định 15, cổng cách
  1 m chỉ cho 75/14 ≈ 5,4 khung; cách 2 m cho 75/7 ≈ 10,7 khung.
  Độ trễ 3 khung = 14/25 m quãng đường mù.
- **Trôi hướng và OOD**: sai số turn ±1 với xác suất 1/4 mỗi phía:
  sau 6 turn P(đúng hướng) = 231/1024 ≈ 22,6%, sau 12 turn
  ≈16,1%. Turn uniform {−3..3} với huấn luyện |turn| ≤ 2: track 8
  turn không turn OOD nào chỉ 390625/5764801 ≈ 6,8% — track "chưa
  thấy" vẫn phải nằm trong họ primitive mới bay được, đúng điều
  kiện giả thuyết của bài báo.
- **Số của abstract**: 190 cổng/40 trial = 19/4 cổng mỗi trial;
  0 lỗi trong 190 cổng cho cận trên 95% của xác suất lỗi/cổng
  ≈1,56% (float; rule-of-three 3/190) nếu các cổng độc lập — 100%
  quan sát được chưa phải 100% bảo đảm.

## Chạy

```bash
python3 -m unittest discover -s tests   # 17 test
python3 -m benchmarks.bench             # 12 bảng census, ~3 giây
```

## English summary

Exact-`Fraction` census of compositional gate-track generalisation,
inspired by the abstract of arXiv:2612.38358 (TrackMotif). Tracks are
turn sequences; a primitive family covers a track when every 2- or
3-turn window lies in the family. Findings: feasible primitives are
plentiful (85/125 triples) yet covered tracks decay exponentially
(≈5.3% at 12 turns); pair vs triple primitives cross over at track
length 6; k-primitive coverage is a threshold phenomenon (best 12 of
27 triples cover only 116/729 tracks); unobserved lateral velocity
makes every observation class ambiguous (majority accuracy 11/25),
partly fixed by a gyro-sign channel (19/25); a 5% switch error rate
leaves only ≈37.7% error-free 19-gate runs without recovery, ≈68%
survival with ±1-gate recovery at 10% error; distractor gates need
the given layout (1/(D+1) unaided); 0 failures in 190 gates bounds
the per-gate failure rate at ≈1.56% (95%, float). Toy model only —
no reproduction of the original policy or measurements.

## Giấy phép

MIT.
