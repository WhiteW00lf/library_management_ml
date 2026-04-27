from faker import Faker
import pandas as pd
import numpy as np
import boto3
from datetime import timedelta

fake = Faker()
np.random.seed(42)

N_USERS   = 500
N_AUTHORS = 50
N_BOOKS   = 200
N_BORROWS = 5000

s3_client   = boto3.client('s3')
BUCKET      = 'library-management-ml'
RAW_PREFIX  = 'raw/'
LOCAL_PATH  = 'C:\\Users\\Surya\\Documents\\DE\\library_management\\data\\'

def upload(filename):
    s3_client.upload_file(
        LOCAL_PATH + filename,
        BUCKET,
        RAW_PREFIX + filename
    )
    print(f"{filename} uploaded to S3")

def generate_authors():
    df = pd.DataFrame({
        'id':   range(1, N_AUTHORS + 1),
        'name': [fake.name() for _ in range(N_AUTHORS)]
    })
    df.to_csv(LOCAL_PATH + 'authors.csv', index=False)
    upload('authors.csv')
    return df

def generate_books(authors):
    df = pd.DataFrame({
        'id':        range(1, N_BOOKS + 1),
        'name':      [fake.sentence(nb_words=4).rstrip('.') for _ in range(N_BOOKS)],
        'author_id': np.random.choice(authors['id'], size=N_BOOKS)  # real author IDs
    })
    df.to_csv(LOCAL_PATH + 'books.csv', index=False)
    upload('books.csv')
    return df

def generate_users():
    statuses = np.random.choice(
        ['active', 'suspended'],
        size=N_USERS,
        p=[0.85, 0.15]
    )
    df = pd.DataFrame({
        'id':      range(1, N_USERS + 1),
        'name':    [fake.first_name() for _ in range(N_USERS)],
        'surname': [fake.last_name()  for _ in range(N_USERS)],
        'address': [fake.address().replace('\n', ', ') for _ in range(N_USERS)],
        'status':  statuses
    })
    df.to_csv(LOCAL_PATH + 'users.csv', index=False)
    upload('users.csv')
    return df

def generate_borrows(users, books):
    records = []
    for i in range(1, N_BORROWS + 1):
        user    = users.sample(1).iloc[0]        
        book_id = np.random.choice(books['id'])  

        borrow_date = fake.date_between(start_date='-2y', end_date='today')
        due_date    = borrow_date + timedelta(days=14)

        # Bake in the ML signal
        if user['status'] == 'suspended':
            is_overdue = np.random.rand() < 0.75  # 75% overdue
        else:
            is_overdue = np.random.rand() < 0.15  # 15% overdue

        if is_overdue:
            return_date = due_date + timedelta(days=np.random.randint(1, 30))
        else:
            return_date = due_date - timedelta(days=np.random.randint(0, 13))

        # 10% not yet returned
        if np.random.rand() < 0.10:
            return_date = None

        records.append({
            'id':          i,
            'borrower_id': int(user['id']),
            'book_id':     int(book_id),
            'borrow_date': borrow_date,
            'due_date':    due_date,
            'return_date': return_date
        })

    df = pd.DataFrame(records)
    df.to_csv(LOCAL_PATH + 'borrowers.csv', index=False)
    upload('borrowers.csv')
    return df


authors  = generate_authors()
books    = generate_books(authors)
users    = generate_users()
borrows  = generate_borrows(users, books)

print(f"\nOverdue rate : {(borrows['return_date'].notna() & (borrows['return_date'] > borrows['due_date'])).mean():.1%}")
print("Done.")