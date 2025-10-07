from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from pysat.solvers import Glucose3
import time

chrome = "/usr/local/bin/chromedriver"

url = "https://www.nytimes.com/puzzles/sudoku"

service = Service(chrome)

driver = webdriver.Chrome(service=service)

driver.get(url)

# wait for the page to load
time.sleep(5)

# close tutorial
close_tutorial_select = 'button[aria-label="Close"]'

wait = WebDriverWait(driver, 3) 
close_tutorial = wait.until(
    EC.element_to_be_clickable((By.CSS_SELECTOR, close_tutorial_select))
)

close_tutorial.click()

# extract each cell from the website
cells = driver.find_elements(By.CSS_SELECTOR, 'div[data-testid^="sudoku-cell-"]')

puzzle = [[0 for _ in range(9)] for _ in range(9)]

for cell in cells:
    cell_id = int(cell.get_attribute("data-cell"))
    value = cell.get_attribute("aria-label")

    r, c = divmod(cell_id, 9)

    if value == "empty":
        puzzle[r][c] = 0
    else:
        puzzle[r][c] = int(value)

for r in puzzle:
    print(r)


def varnum(r, c, d):
    return 100*r + 10*c + d

solver = Glucose3()

# Rule 1: each cell has ≥1 digit
for r in range(9):
    for c in range(9):
        solver.add_clause([varnum(r, c, d) for d in range(1, 10)])

# Rule 2: each cell has ≤1 digit
for r in range(9):
    for c in range(9):
        for d1 in range(1, 10):
            for d2 in range(d1+1, 10):
                solver.add_clause([-varnum(r, c, d1), -varnum(r, c, d2)])

# Rule 3–5: uniqueness constraints for rows, columns, blocks
for d in range(1, 10):
    for r in range(9):
        for c1 in range(9):
            for c2 in range(c1+1, 9):
                solver.add_clause([-varnum(r, c1, d), -varnum(r, c2, d)])
    for c in range(9):
        for r1 in range(9):
            for r2 in range(r1+1, 9):
                solver.add_clause([-varnum(r1, c, d), -varnum(r2, c, d)])
    for br in range(3):
        for bc in range(3):
            block = [(3*br + dr, 3*bc + dc) for dr in range(3) for dc in range(3)]
            for i in range(9):
                for j in range(i+1, 9):
                    r1, c1 = block[i]
                    r2, c2 = block[j]
                    solver.add_clause([-varnum(r1, c1, d), -varnum(r2, c2, d)])

# Clues
for r in range(9):
    for c in range(9):
        if puzzle[r][c] != 0:
            solver.add_clause([varnum(r, c, puzzle[r][c])])

solver.solve()
model = solver.get_model()

solution = [[0]*9 for _ in range(9)]
for v in model:
    if v > 0:
        d = v % 10
        c = (v // 10) % 10
        r = v // 100
        if 0 <= r <= 8 and 0 <= c <= 8 and 1 <= d <= 9:
            solution[r][c] = d

for r in solution:
    print(r)

wait = WebDriverWait(driver, 10)
body = driver.find_element(By.TAG_NAME, 'body')

# insert solved puzzle in the website
for r in range(9):
    for c in range(9):
        if puzzle[r][c] == 0:
            val = solution[r][c]
            cell_id = 9 * r + c
            
            cell_selector = f'div[data-cell="{cell_id}"]'
            cell = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, cell_selector)))

            try:
                cell.click()
            except Exception as e:
                pass 
            
            # insert the value on the board
            body.send_keys(str(val))
            
            time.sleep(0.001) 

while(True):
    continue