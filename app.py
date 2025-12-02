from flask import Flask, request, render_template, redirect, url_for
from base32 import encodeToBase32, decodeFromBase32

app = Flask(__name__, template_folder='templates')


def group_string(data_string: str,
                 group_size: int = 3,
                 separator: str = '-') -> str:
    """Groups a string into substrings separated by a dash."""
    if group_size <= 0:
        return data_string

    result = []
    for i in range(0, len(data_string), group_size):
        result.append(data_string[i:i + group_size])
    return separator.join(result)


# Root redirection
@app.route('/', methods=['GET'])
def index():
    return redirect(url_for('encode_page'))


# Encoding Route
@app.route('/encode', methods=['GET', 'POST'])
def encode_page():
    context = {}
    if request.method == 'POST':
        serial_input = request.form['serial_input'].strip()
        context['input_value'] = serial_input

        if not serial_input.isdigit() or len(serial_input) > 10:
            context[
                'error'] = "Input must be a numerical value up to 10 digits."
        else:
            try:
                number_to_encode = int(serial_input)
                encoded_id = encodeToBase32(number_to_encode)

                context['encoded_id'] = group_string(encoded_id)
                context['checksum_char'] = encoded_id[-1]

            except ValueError as e:
                context['error'] = str(e)

    return render_template('encode.html', **context)


# Decoding/Validation Route
@app.route('/decode', methods=['GET', 'POST'])
def decode_page():
    context = {}
    if request.method == 'POST':
        base32_input = request.form['base32_input'].strip()
        context['input_value'] = base32_input

        if not base32_input:
            context['error'] = "Please enter an alphanumeric ID."
        else:
            try:
                print(f"Input = {base32_input}")
                decoded_result = decodeFromBase32(base32_input)
                context['decoded_result'] = decoded_result
                print(f"Output = {decoded_result}")
            except ValueError as e:
                context['error'] = str(e)

    return render_template('decode.html', **context)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
