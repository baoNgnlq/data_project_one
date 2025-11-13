import pandas as pd
import numpy as np
import re
"""
This function is used for normalizing data of "Salary: column from Source file.
    - "Thoả thuận" → (NaN, NaN, "Thoả thuận")
    - "X - Y triệu" → (X, Y, None)
    - "Tới X triệu" / "Lên đến X triệu" → (NaN, X, None)
    - "Trên X triệu" → (X, NaN, None)
    - "X triệu" → (X, X, None)
    - USD values (e.g., "1,000 USD") → converted to million VND using fixed rate
    - Fallback: any numeric pattern (e.g., "1000 - 2000") treated as million VND
    Parameters:
    -----------
    s : str or NaN
        The raw salary string from the dataset (e.g., "10 - 20 triệu", "Thoả thuận")

    Returns:
    --------
    tuple[float | np.nan, float | np.nan, str | None]
        - min_salary: Lower bound in million VND (NaN if not specified)
        - max_salary: Upper bound in million VND (NaN if not specified)
        - note: Original string if parsing fails or special case (e.g., "Thoả thuận"); None otherwise

    Notes:
    ------
    - USD conversion uses a fixed rate of 24,500 VND/USD (update USD_RATE if needed)
    - All numeric values are returned in **million VND** for consistency
    - Designed for integration in ETL pipelines with robust error handling"""

# 1. Đọc file CSV
df = pd.read_csv('data/data.csv')  # Thay bằng tên file thực tế

def normalize_salary(s):
    if pd.isna(s):
        return np.nan, np.nan, np.nan

    s = s.strip()

    if re.fullmatch(r'(?i)th[oỏ]ả\s*thuận|negotiable|thoả thuận', s):
        return np.nan, np.nan, s

    s = re.sub(r'\s+', ' ', s)
    s = s.replace(',', '')

    # Filters USD numbers in Salary column
    USD_RATE = 24_500
    if 'USD' in s.upper():
        # Extracts all numbers (both Int and Float) in the string s
        nums = re.findall(r'\d+(?:\.\d+)?', s)
        # Converts all numbers to Float type
        nums = [float(n) for n in nums]
        if not nums:
            return np.nan, np.nan, s
        if any(word in s.lower() for word in ['tới','lên','đến', 'trên']):
            return nums[0] * USD_RATE / 1_000_000, np.nan, None
        if len(nums) == 1:
            v = nums[0] * USD_RATE / 1_000_000
            return v, v, None
        return nums[0]*USD_RATE/1_000_000, nums[1]*USD_RATE/1_000_000, None
    # Filters triệu in Salary column
    if 'triệu' in s.lower():
        # Extracts all numbers (both Int and Float) in the string s
        nums = re.findall(r'\d+(?:\.\d+)?', s)
        # Converts all numbers to Float type
        nums = [float(n) for n in nums]
        if not nums:
            return np.nan, np.nan, s
        if any(word in s.lower() for word in ['tới','lên','đến', 'trên']):
            return np.nan, nums[0], None
        if 'trên' in s.lower():
            return nums[0], np.nan, None
        if len(nums)>=2:
            return nums[0], nums[1], None
        v = nums[0]
        return v, v, None

    nums = [float(n) for n in re.findall(r'\d+(?:\.\d+)?', s)]
    if nums:
        if len(nums)==1:
            return nums[0], nums[0], None
        return nums[0], nums[1], None
    return np.nan, np.nan, s

# Normalize data in 'salary' column then export to 3 column
df[['salary_min', 'salary_max', 'salary_note']] = df['salary'].apply(
    lambda x: pd.Series(normalize_salary(x))
)

# Delete column 'salary'
df = df.drop('salary', axis=1)

# Export extracted data
df.to_csv('results/jobs_normalized_salary.csv', index=False, encoding='utf-8-sig')
print("Đã chuẩn hóa xong! File lưu tại: jobs_normalized_salary.csv")