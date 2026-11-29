import os
import numpy as np
import matplotlib
matplotlib.use("Agg")  # simpan gambar ke file, tanpa popup
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

batch_size = 200
epochs = 5000           # sebenarnya jumlah step/iterasi (samakan dengan gan_mnist.py)
z_dim = 100
out_dir = "samples_cgan"
os.makedirs(out_dir, exist_ok=True)

# Noise & label untuk visualisasi (digit 0-9)
z_vis = tf.random.normal([10, z_dim])
y_vis = tf.constant(np.eye(10), dtype="float32")

# Load data
(x_train, y_train), _ = keras.datasets.mnist.load_data()
x_train = (x_train / 255.0).astype("float32")
y_train = tf.one_hot(y_train, depth=10, dtype="float32")
data_iter = iter(
    tf.data.Dataset.from_tensor_slices((x_train, y_train))
    .shuffle(4 * batch_size)
    .batch(batch_size)
    .repeat()
)


# Models
def Generator():
    z = layers.Input(shape=(z_dim,))
    y = layers.Input(shape=(10,))

    x = layers.Concatenate()([z, y])
    x = layers.Dense(3 * 3 * 512)(x)
    x = layers.Reshape((3, 3, 512))(x)

    x = layers.Conv2DTranspose(256, 3, 2, "valid")(x)
    x = layers.BatchNormalization()(x)
    x = layers.LeakyReLU(0.2)(x)

    x = layers.Conv2DTranspose(128, 4, 2, "same")(x)
    x = layers.BatchNormalization()(x)
    x = layers.LeakyReLU(0.2)(x)

    x = layers.Conv2DTranspose(1, 4, 2, "same", activation="sigmoid")(x)
    out = layers.Reshape((28, 28))(x)

    return keras.Model([z, y], out)


def Discriminator():
    X = layers.Input(shape=(28, 28))
    Y = layers.Input(shape=(10,))

    # label dijadikan "channel" tambahan seukuran gambar
    y = layers.Reshape((1, 1, 10))(Y)
    y = layers.UpSampling2D(size=28)(y)          # (28, 28, 10)
    x = layers.Reshape((28, 28, 1))(X)
    x = layers.Concatenate()([x, y])

    x = layers.Conv2D(128, 4, 2, "same")(x)

    x = layers.Conv2D(256, 4, 2, "same")(x)
    x = layers.BatchNormalization()(x)
    x = layers.LeakyReLU(0.2)(x)

    x = layers.Conv2D(512, 4, 2, "same")(x)
    x = layers.BatchNormalization()(x)
    x = layers.LeakyReLU(0.2)(x)

    out = layers.Dense(1)(x)

    return keras.Model([X, Y], out)


G = Generator()
D = Discriminator()

# Loss functions
cross_entropy = keras.losses.BinaryCrossentropy(from_logits=True)


def G_loss(d_fake):
    return cross_entropy(tf.ones_like(d_fake), d_fake)


def D_loss(d_real, d_fake):
    return cross_entropy(tf.ones_like(d_real), d_real) + \
           cross_entropy(tf.zeros_like(d_fake), d_fake)


# Optimizers
G_opt = keras.optimizers.Adam(2e-4)
D_opt = keras.optimizers.Adam(2e-4)


@tf.function
def train_step(x_real, y):
    z_mb = tf.random.normal([tf.shape(x_real)[0], z_dim])
    with tf.GradientTape() as G_tape, tf.GradientTape() as D_tape:
        x_fake = G([z_mb, y], training=True)
        d_real = D([x_real, y], training=True)
        d_fake = D([x_fake, y], training=True)
        g_loss = G_loss(d_fake)
        d_loss = D_loss(d_real, d_fake)
    G_grad = G_tape.gradient(g_loss, G.trainable_variables)
    D_grad = D_tape.gradient(d_loss, D.trainable_variables)
    G_opt.apply_gradients(zip(G_grad, G.trainable_variables))
    D_opt.apply_gradients(zip(D_grad, D.trainable_variables))
    return g_loss, d_loss


def save_samples(step):
    imgs = G([z_vis, y_vis], training=False).numpy()
    plt.figure(figsize=(10, 4))
    for i in range(10):
        plt.subplot(2, 5, i + 1)
        plt.imshow(imgs[i] * 255.0, cmap="gray")
        plt.title(str(i))
        plt.axis("off")
    plt.savefig(os.path.join(out_dir, f"step_{step:05d}.png"))
    plt.close()


# Train
for epoch in range(epochs):
    x_real, y = next(data_iter)
    g_loss, d_loss = train_step(x_real, y)

    if epoch % 100 == 0:
        print(f"epoch: {epoch + 1}; G_loss: {float(g_loss):.6f}; D_loss: {float(d_loss):.6f}")
        save_samples(epoch)

G.save("generator_cgan.keras")
print("Selesai. Hasil gambar ada di folder 'samples_cgan/'.")
