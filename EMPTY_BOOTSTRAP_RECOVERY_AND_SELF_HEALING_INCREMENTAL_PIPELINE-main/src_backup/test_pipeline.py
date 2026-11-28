from incremental import process_incremental_data
from monitoring import check_pipeline_health


def run_test(test_name, test_function):

    print("\n" + "=" * 60)
    print(test_name)
    print("=" * 60)

    try:
        result = test_function()

        print("RESULT: PASS")
        print("Output:", result)

        return True

    except Exception as error:

        print("RESULT: FAIL")
        print("Error:", error)

        return False


# ---------------------------------------------------------
# TEST 1 — PIPELINE HEALTH
# ---------------------------------------------------------

def test_health():

    result = check_pipeline_health()

    return result


# ---------------------------------------------------------
# TEST 2 — NO NEW DATA
# ---------------------------------------------------------

def test_no_new_data():

    result = process_incremental_data(
        simulate_failure=False
    )

    return result


# ---------------------------------------------------------
# TEST RUNNER
# ---------------------------------------------------------

if __name__ == "__main__":

    print("\n")
    print("#" * 60)
    print("SELF-HEALING PIPELINE TEST SUITE")
    print("#" * 60)

    results = []

    results.append(
        run_test(
            "TC01 - Pipeline Health Check",
            test_health
        )
    )

    results.append(
        run_test(
            "TC02 - No New Data",
            test_no_new_data
        )
    )

    print("\n" + "#" * 60)
    print("TEST SUMMARY")
    print("#" * 60)

    print("Tests executed:", len(results))
    print("Tests passed:", sum(results))
    print("Tests failed:", len(results) - sum(results))

    if all(results):

        print("\nALL TESTS PASSED")

    else:

        print("\nSOME TESTS FAILED")