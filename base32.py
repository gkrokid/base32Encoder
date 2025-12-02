import sys
import argparse

# The 32 valid characters, excluding I, L, O, U.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
BASE = 32


def generate_checksum(data_string: str) -> str:
    """
    Calculates a Crockford Modulus 32 checksum character for the input string.
    The checksum is the sum of the positional values of the characters, modulo 32.
    """
    value_map = {char: i for i, char in enumerate(ALPHABET)}

    total_sum = 0
    # Calculate sum based on the position value of each character (0-31)
    for char in data_string.upper():
        total_sum += value_map.get(char, 0)

    checksum_value = total_sum % BASE

    # Return the checksum character
    return ALPHABET[checksum_value]


def encodeToBase32(number: int) -> str:
    """
    Encodes a positive integer into a Crockford Base32 string.
    Args:
        number: The integer (up to 64-bit size) to encode.
    Returns:
        The encoded Base32 string (with appended checksum).
    """
    if number < 0:
        raise ValueError("Input must be a non-negative integer.")
    if number == 0:
        return '0'

    encoded_chars = []

    while number > 0:
        remainder = number % BASE
        # Insert the character corresponding to the remainder
        encoded_chars.append(ALPHABET[remainder])
        number //= BASE

    # Reverse the characters to get the correct order (least significant last)
    core_id = "".join(reversed(encoded_chars))

    checksum = generate_checksum(core_id)
    return core_id + checksum


def decodeFromBase32(base32_string: str) -> dict:
    """
    Decodes a Crockford Base32 string, performing validation.
    Returns a dictionary containing the validation result and decoded serial.
    """
    if not base32_string or len(base32_string) < 2:
        return {
            'valid': False,
            'serial_number': 0,
            'input_checksum': 'N/A',
            'expected_checksum': 'N/A'
        }

    # 1. Separate the core data from the checksum
    core_id_data = base32_string[:-1]
    input_checksum = base32_string[-1].upper()

    # 2. Clean the core data (handle transcription errors and hyphens)
    clean_core_id = []
    for char in core_id_data:
        upper_c = char.upper()
        if upper_c == '-': continue
        if upper_c == 'I' or upper_c == 'L': upper_c = '1'
        elif upper_c == 'O': upper_c = '0'
        clean_core_id.append(upper_c)

    clean_core_id_str = "".join(clean_core_id)

    # 3. Verify Checksum
    expected_checksum = generate_checksum(clean_core_id_str)
    checksum_valid = (expected_checksum == input_checksum)

    if not checksum_valid:
        return {
            'valid': False,
            'serial_number': 0,
            'input_checksum': input_checksum,
            'expected_checksum': expected_checksum
        }

    # 4. Decode the integer if validation passes
    decoded_number = 0
    power = 0

    for char in reversed(clean_core_id_str):
        try:
            value = ALPHABET.index(char)
        except ValueError:
            # Should not happen if clean_core_id_str only contains ALPHABET chars
            return {
                'valid': False,
                'serial_number': 0,
                'input_checksum': input_checksum,
                'expected_checksum': expected_checksum
            }

        decoded_number += value * (BASE**power)
        power += 1

    return {
        'valid': True,
        'serial_number': decoded_number,
        'input_checksum': input_checksum,
        'expected_checksum': expected_checksum
    }


def alphanumeric_to_integer(alphanumeric_str: str) -> int:
    """
    Converts a mixed alphanumeric string (like a complex serial number)
    into a very large integer in preparation for Base32 encoding.
    This treats the string as a number in Base36 itself.
    """
    number = 0
    for char in alphanumeric_str.upper():
        try:
            value = ALPHABET.index(char)
        except ValueError:
            # We treat external characters as an encoding failure for simplicity
            raise ValueError(f"Character '{char}' not in Base32 alphabet.")

        number = number * BASE + value
    return number


def main():
    parser = argparse.ArgumentParser(
        description=
        "Crockford Base32 Encoder and Decoder Utility (with checksum).")

    # Define argument for input data
    parser.add_argument(
        "INPUT",
        help="The integer (for encoding) or Base32 string (for decoding).")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "-e",
        "--encode",
        action="store_true",
        help="Encode an integer to a Base32 string with checksum.")
    group.add_argument(
        "-d",
        "--decode",
        action="store_true",
        help="Decode a Base32 string to an integer, verifying checksum.")

    args = parser.parse_args()

    try:
        if args.encode:
            # Check if input is a pure integer or requires alphanumeric conversion
            try:
                number_to_encode = int(args.INPUT)
            except ValueError:
                # If it's not a pure number, assume it's a complex serial and convert it to an integer first
                number_to_encode = alphanumeric_to_integer(args.INPUT)

            encoded_id = encodeToBase32(number_to_encode)
            print(encoded_id)

        elif args.decode:
            # The decode function automatically handles checksum validation
            decode = decodeFromBase32(args.INPUT)
            if decode['valid']:
                print(decode['serial_number'])
            else:
                print(f"Error in decoding", file=sys.stderr)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
