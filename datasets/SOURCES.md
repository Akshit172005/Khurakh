# Where the medicine data comes from

`medicines.csv.gz` is built by `backend/tools/build_dataset.py`, then corrected
by `backend/tools/add_full_ingredients.py`.

- Names, uses, side effects, substitutes and classes: All India Drug Bank
  (Kaggle: ankushpoddar/all-india-drug-bank-database).
- Prices and makers for about 6,000 medicines: `FINAL_DATASET.csv`.
- Ingredients: `DATA/updated_indian_medicine_data.csv` from
  https://github.com/junioralive/Indian-Medicine-Dataset, downloaded
  27 December 2026. That project doesn't say where its data was collected, and
  it has not been checked against an official source.

The last one is used under this licence:

```
MIT License

Copyright (c) 2024 JuniorAlive

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
