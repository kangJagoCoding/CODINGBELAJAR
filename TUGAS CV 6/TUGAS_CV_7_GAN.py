import os
import matplotlib
matplotlib.use("Agg")  # simpan gambar ke file, tanpa popup
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow import keras

batch_size = 100
epochs = 5000           # sebenarnya jumlah step/iterasi (samakan dengan cgan_mnist.py)
z_dim = 20
out_dir = "samples_gan"
os.makedirs(out_dir, exist_ok=True)

# Noise untuk visualisasi
z_vis = tf.random.normal([10, z_dim])

# Load data
(x_train, _), _ = keras.datasets.mnist.load_data()
x_train = (x_train / 255.0).astype("float32")
x_iter = iter(
    tf.data.Dataset.from_tensor_slices(x_train)
    .shuffle(4 * batch_size)
    .batch(batch_size)
    .repeat()
)

# Generator
G = keras.Sequential([
    keras.layers.Input(shape=(z_dim,)),
    keras.layers.Dense(28 * 28 // 2, activation="relu"),
    keras.layers.Dense(28 * 28, activation="sigmoid"),
    keras.layers.Reshape((28, 28)),
])

# Discriminator
D = keras.Sequential([
    keras.layers.Input(shape=(28, 28)),
    keras.layers.Flatten(),
    keras.layers.Dense(28 * 28 // 2, activation="relu"),
    keras.layers.Dense(1),
])

# Loss functions
cross_entropy = keras.losses.BinaryCrossentropy(from_logits=True)


def G_loss(d_fake):
    return cross_entropy(tf.ones_like(d_fake), d_fake)


def D_loss(d_real, d_fake):
    return cross_entropy(tf.ones_like(d_real), d_real) + \
           cross_entropy(tf.zeros_like(d_fake), d_fake)


# Optimizers
G_opt = keras.optimizers.Adam(1e-4)
D_opt = keras.optimizers.Adam(1e-4)


@tf.function
def train_step(x_real):
    z_mb = tf.random.normal([tf.shape(x_real)[0], z_dim])
    with tf.GradientTape() as G_tape, tf.GradientTape() as D_tape:
        x_fake = G(z_mb, training=True)
        d_real = D(x_real, training=True)
        d_fake = D(x_fake, training=True)
        g_loss = G_loss(d_fake)
        d_loss = D_loss(d_real, d_fake)
    G_grad = G_tape.gradient(g_loss, G.trainable_variables)
    D_grad = D_tape.gradient(d_loss, D.trainable_variables)
    G_opt.apply_gradients(zip(G_grad, G.trainable_variables))
    D_opt.apply_gradients(zip(D_grad, D.trainable_variables))
    return g_loss, d_loss


def save_samples(step):
    imgs = G(z_vis, training=False).numpy()
    plt.figure(figsize=(10, 4))
    for i in range(10):
        plt.subplot(2, 5, i + 1)
        plt.imshow(imgs[i] * 255.0, cmap="gray")
        plt.axis("off")
    plt.savefig(os.path.join(out_dir, f"step_{step:05d}.png"))
    plt.close()


# Train
for epoch in range(epochs):
    x_real = next(x_iter)
    g_loss, d_loss = train_step(x_real)

    if epoch % 100 == 0:
        print(f"epoch: {epoch + 1}; G_loss: {float(g_loss):.6f}; D_loss: {float(d_loss):.6f}")
        save_samples(epoch)

G.save("generator_gan.keras")
print("Selesai. Hasil gambar ada di folder 'samples_gan/'.")
