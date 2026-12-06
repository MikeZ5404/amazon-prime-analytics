import pytest
pyspark=pytest.importorskip("pyspark")
from pyspark.sql import SparkSession
from etl.src.cleaning import clean
from shared.settings import COLUMNS

@pytest.fixture(scope="module")
def spark():
    session=SparkSession.builder.master("local[1]").appName("cleaning-tests").config("spark.sql.legacy.timeParserPolicy","CORRECTED").getOrCreate()
    yield session
    session.stop()

def test_dates_genres_duration_and_missing_label(spark):
    # Explicit unit fixture, never published as catalog data.
    rows=[("s1","Movie"," Title ","","Actor","US, Canada","September 24, 2021","2020","","90 min"," Drama, Comedy, Drama ","A story."),
          ("s2","TV Show","Series","","","","invalid","2019","TV-14","2 Seasons","Drama","Another story.")]
    result=clean(spark.createDataFrame(rows,COLUMNS),"a"*64).orderBy("show_id").collect()
    assert result[0].title=="Title"
    assert result[0].genres==["Drama","Comedy"]
    assert result[0].duration_minutes==90 and result[0].seasons is None
    assert str(result[0].date_added)=="2021-09-24"
    assert result[0].rating is None
    assert result[1].seasons==2 and result[1].duration_minutes is None
    assert result[1].date_added is None

def test_nonpositive_duration_is_unknown(spark):
    row=("s3","Movie","Quality fixture","","","","","2019","G","0 min","Comedy","Quality fixture only.")
    result=clean(spark.createDataFrame([row],COLUMNS),"b"*64).first()
    assert result.duration=="0 min"
    assert result.duration_minutes is None

def test_internal_whitespace_is_normalized(spark):
    row=("s4","Movie"," A   title  ","John   Smith","","","","2019","G","90 min"," Drama , Comedy ","A   real text fixture.")
    result=clean(spark.createDataFrame([row],COLUMNS),"c"*64).first()
    assert result.title=="A title"
    assert result.director=="John Smith"
    assert result.description=="A real text fixture."

