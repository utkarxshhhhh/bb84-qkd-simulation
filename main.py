#!/usr/bin/env python3
import argparse
import cirq
import numpy as np


class QuantumRandomNumberGenerator:
    def generate_binary_array(self, length):
        return np.random.randint(0, 2, length)


def run(n=2, eve=True):
    simulator = cirq.Simulator()
    qrng = QuantumRandomNumberGenerator()
    string_length = 4 * n

    print(f"--- STARTING BB84 PROTOCOL (Eve is {'LISTENING' if eve else 'NOT LISTENING'}) ---\n")

    print("Step 1: Alice generates bits and bases...")
    alice_bits = qrng.generate_binary_array(string_length)
    alice_bases = qrng.generate_binary_array(string_length)

    alice_qubits = cirq.NamedQubit.range(string_length, prefix='q_')
    quantum_channel = cirq.Circuit()

    for idx in range(string_length):
        if alice_bits[idx] == 1:
            quantum_channel.append(cirq.X(alice_qubits[idx]))
        if alice_bases[idx] == 1:
            quantum_channel.append(cirq.H(alice_qubits[idx]))

    if eve:
        print("Step 2: WARNING - Eve is intercepting the channel!")

        eve_bases = qrng.generate_binary_array(string_length)

        for idx in range(string_length):
            if eve_bases[idx] == 1:
                quantum_channel.append(cirq.H(alice_qubits[idx]))

        quantum_channel.append(cirq.measure(*alice_qubits, key="eve_measurement"))

        results = simulator.run(quantum_channel, repetitions=1)
        eve_measured_bits = results.measurements["eve_measurement"][0]

        bob_qubits = cirq.NamedQubit.range(string_length, prefix='eq_')
        quantum_channel = cirq.Circuit()

        for idx in range(string_length):
            if int(eve_measured_bits[idx]) == 1:
                quantum_channel.append(cirq.X(bob_qubits[idx]))
            if eve_bases[idx] == 1:
                quantum_channel.append(cirq.H(bob_qubits[idx]))

    else:
        print("Step 2: Channel is secure. Qubits travel to Bob.")
        bob_qubits = alice_qubits

    print("Step 3: Bob receives qubits and measures...")
    bob_bases = qrng.generate_binary_array(string_length)

    for idx in range(string_length):
        if bob_bases[idx] == 1:
            quantum_channel.append(cirq.H(bob_qubits[idx]))

    quantum_channel.append(cirq.measure(*bob_qubits, key="bob_measurement"))

    results = simulator.run(quantum_channel, repetitions=1)
    bob_bits = results.measurements["bob_measurement"][0]

    print("Step 4: Sifting (Matching Bases)...")

    matching_bases_indices = (alice_bases == bob_bases)

    alice_sifted_key = alice_bits[matching_bases_indices]
    bob_sifted_key = bob_bits[matching_bases_indices]

    print(f"  Raw bits generated: {string_length}")
    print(f"  Bits kept after sifting: {len(alice_sifted_key)}")

    print("Step 5: Error Checking...")

    sample_size = len(alice_sifted_key) // 4
    test_indices = np.arange(sample_size)

    alice_sample = alice_sifted_key[test_indices]
    bob_sample = bob_sifted_key[test_indices]

    errors = int(np.sum(alice_sample != bob_sample))
    error_rate = errors / sample_size if sample_size > 0 else 0

    print(f"  Test Sample Size: {sample_size}")
    print(f"  Errors Found: {errors}")
    print(f"  Error Rate: {error_rate:.2%}")

    if error_rate > 0:
        print("\n[!] SECURITY ALERT: Errors detected! Eve might be listening.")
        print("    Protocol Aborted.")
    else:
        print("\n[+] Check Passed: No errors detected.")

        alice_final_raw = alice_sifted_key[sample_size:]
        bob_final_raw = bob_sifted_key[sample_size:]

        print("Step 6: Privacy Amplification (Hashing)...")

        final_key_len = int(len(alice_final_raw) * 0.8)

        if final_key_len > 0 and len(alice_final_raw) > 0:
            np.random.seed(123)
            hashing_matrix = np.random.randint(0, 2, (final_key_len, len(alice_final_raw)))

            alice_secret_key = np.mod(hashing_matrix.dot(alice_final_raw), 2)
            bob_secret_key = np.mod(hashing_matrix.dot(bob_final_raw), 2)

            print(f"  Final Key Length: {len(alice_secret_key)}")
            print(f"  Alice Key: {alice_secret_key}")
            print(f"  Bob Key:   {bob_secret_key}")

            if np.array_equal(alice_secret_key, bob_secret_key):
                print("\nSUCCESS: Secure Shared Key Established!")
            else:
                print("\nFAIL: Keys do not match (should not happen if Error Rate was 0).")
        else:
            print("Not enough bits left for Privacy Amplification.")


def main():
    parser = argparse.ArgumentParser(description='BB84 QKD simulation (toy example).')
    parser.add_argument('-n', type=int, default=2, help='Parameter n (string length = 4*n)')
    parser.add_argument('--no-eve', dest='eve', action='store_false', help='Disable Eve (make channel secure)')
    args = parser.parse_args()
    run(n=args.n, eve=args.eve)


if __name__ == '__main__':
    main()
